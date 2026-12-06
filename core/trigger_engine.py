from datetime import datetime, timezone, timedelta
from collections import deque, OrderedDict
from uuid import uuid4
from copy import deepcopy
import json

from database.event_storage import EventStorage
from core.event_queue import EventQueue


class TriggerEngine:

    MAX_RETRIES = 2
    RETRY_DELAYS = (5, 15)

    def __init__(self):
        self.handlers = {}
        self.history = deque(maxlen=1000)
        self.processed_events = OrderedDict()
        self.max_processed_events = 5000

        self.storage = EventStorage()
        self.storage.initialize_recovery()
        self.storage.initialize_queue()

        self.queue = EventQueue(max_size=1000)

        self.retry_events = {}
        self.retry_enqueued = set()
        self._restore_recovery()

    def register(self, event_type, handler):
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Invalid event type")

        if not callable(handler):
            raise TypeError("Handler must be callable")

        self.handlers.setdefault(event_type, []).append(handler)

    def unregister(self, event_type, handler):
        if event_type in self.handlers:
            if handler in self.handlers[event_type]:
                self.handlers[event_type].remove(handler)

    def _remember_event(self, event_id):
        self.processed_events[event_id] = True

        while len(self.processed_events) > self.max_processed_events:
            self.processed_events.popitem(last=False)

    def retry_failed_event(self, event_id):
        state = self.storage.get_recovery_state(event_id)

        if state is None or state["status"] != "failed":
            return {"status": "not_failed", "event_id": event_id}

        event_type = state["event_type"]
        handlers = self.handlers.get(event_type, [])

        if not handlers:
            return {
                "status": "no_handlers",
                "event_id": event_id,
                "event_type": event_type
            }

        restored = self.storage.requeue_failed_recovery(event_id)

        if not restored:
            return {"status": "not_requeued", "event_id": event_id}

        self.retry_events.pop(event_id, None)
        self.retry_enqueued.discard(event_id)

        self._restore_recovery()

        return {
            "status": "requeued",
            "event_id": event_id
        }

    def _restore_recovery(self):
        for row in self.storage.get_pending_recovery_events():
            if not row.get("payload"):
                continue

            event = {
                "event_id": row["event_id"],
                "event_type": row["event_type"],
                "conversation_id": row["conversation_id"],
                "priority": row["priority"],
                "payload": json.loads(row["payload"])
            }

            self.retry_events[event["event_id"]] = {
                "event": event,
                "attempts": row["attempts"],
                "successful_handlers": json.loads(
                    row["successful_handlers"] or "[]"
                )
            }

    def submit_event(
        self,
        event_type,
        payload=None,
        conversation_id="default",
        priority=5,
        event_id=None
    ):
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Invalid event type")

        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise ValueError("Invalid conversation ID")

        if not isinstance(priority, int) or isinstance(priority, bool) or not 1 <= priority <= 10:
            raise ValueError("Priority must be between 1 and 10")

        if payload is None:
            payload = {}

        if not isinstance(payload, dict):
            raise TypeError("Payload must be a dictionary")

        event = {
            "event_id": event_id or str(uuid4()),
            "event_type": event_type,
            "conversation_id": conversation_id,
            "priority": priority,
            "payload": deepcopy(payload)
        }

        queue_status = self.storage.enqueue_event(event)

        if queue_status == "full":
            return {
                "event_id": event["event_id"],
                "status": "queue_full",
                "queue_size": self.storage.get_queue_size()
            }

        return {
            "event_id": event["event_id"],
            "status": "queued" if queue_status == "inserted" else "already_queued",
            "queue_size": self.storage.get_queue_size()
        }

    def process_next(self):
        self._enqueue_due_retries()

        event = self.storage.claim_next_event()

        if event is None:
            return None

        event_id = event["event_id"]
        is_retry = event_id in self.retry_events

        try:
            if is_retry:
                result = self._process_retry(event)
            else:
                result = self.dispatch(
                    event_type=event["event_type"],
                    payload=event["payload"],
                    conversation_id=event["conversation_id"],
                    priority=event["priority"],
                    event_id=event_id
                )

        except Exception:
            self.storage.release_queued_event(event_id)
            raise

        self.retry_enqueued.discard(event_id)

        if result and result.get("status") == "no_handlers":
            self.storage.release_queued_event(event_id)
        else:
            self.storage.complete_queued_event(event_id)

        return result

    def pending_events(self):
        return self.storage.get_queue_size()

    def _enqueue_due_retries(self):
        now = datetime.now(timezone.utc).isoformat()
        due_rows = self.storage.get_due_retries(now)

        if not due_rows:
            return

        pending = {
            row["event_id"]: row
            for row in self.storage.get_pending_recovery_events()
        }

        for due in due_rows:
            event_id = due["event_id"]

            if event_id in self.retry_enqueued:
                continue

            state = self.retry_events.get(event_id)

            if state is None:
                row = pending.get(event_id)

                if row is None or not row.get("payload"):
                    continue

                event = {
                    "event_id": event_id,
                    "event_type": row["event_type"],
                    "conversation_id": row["conversation_id"],
                    "priority": row["priority"],
                    "payload": json.loads(row["payload"])
                }

                state = {
                    "event": event,
                    "attempts": row["attempts"],
                    "successful_handlers": json.loads(
                        row["successful_handlers"] or "[]"
                    )
                }

                self.retry_events[event_id] = state

            queue_status = self.storage.enqueue_event(
                deepcopy(state["event"])
            )

            if queue_status in ("inserted", "duplicate"):
                self.retry_enqueued.add(event_id)

    def _process_retry(self, event):
        event_id = event["event_id"]
        state = self.retry_events.get(event_id)

        if state is None:
            return None

        result = self._execute_event(
            event,
            state["attempts"],
            state["successful_handlers"]
        )

        if result["status"] == "processed":
            self.storage.complete_recovery(event_id)
            self.retry_events.pop(event_id, None)
            self._remember_event(event_id)

        return result

    def dispatch(
        self,
        event_type,
        payload=None,
        conversation_id="default",
        priority=5,
        event_id=None
    ):
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Invalid event type")

        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise ValueError("Invalid conversation ID")

        if payload is None:
            payload = {}

        if not isinstance(payload, dict):
            raise TypeError("Payload must be a dictionary")

        if not isinstance(priority, int) or isinstance(priority, bool) or not 1 <= priority <= 10:
            raise ValueError("Priority must be between 1 and 10")

        event_id = event_id or str(uuid4())

        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("Invalid event ID")

        if event_id in self.retry_events:
            return self._process_retry(
                self.retry_events[event_id]["event"]
            )

        if (
            event_id in self.processed_events
            or self.storage.event_exists(event_id)
        ):
            return {
                "event_id": event_id,
                "status": "duplicate"
            }

        event = {
            "event_id": event_id,
            "event_type": event_type,
            "conversation_id": conversation_id,
            "priority": priority,
            "payload": deepcopy(payload)
        }

        return self._execute_event(event, 0, [])

    def _execute_event(self, event, attempts, successful_handlers):
        event_id = event["event_id"]
        results = []
        errors = []
        successful = list(successful_handlers)

        handlers = self.handlers.get(event["event_type"], [])

        if not handlers:
            return {
                "event_id": event_id,
                "event_type": event["event_type"],
                "status": "no_handlers",
                "attempts": attempts
            }

        for index, handler in enumerate(handlers):
            if index in successful:
                continue

            try:
                result = handler(deepcopy(event["payload"]))

                results.append({
                    "handler": index,
                    "status": "success",
                    "result": result
                })

                successful.append(index)

            except Exception as error:
                errors.append({
                    "handler": index,
                    "error": str(error)
                })

        if errors:
            next_attempt = attempts + 1

            if next_attempt <= self.MAX_RETRIES:
                delay = self.RETRY_DELAYS[attempts]
                next_retry = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=delay)
                ).isoformat()

                self.storage.save_recovery_event(
                    event=event,
                    attempts=next_attempt,
                    error=errors,
                    successful_handlers=successful,
                    next_retry=next_retry
                )

                self.retry_events[event_id] = {
                    "event": deepcopy(event),
                    "attempts": next_attempt,
                    "successful_handlers": successful
                }

                status = "partial" if successful else "retry_pending"
            else:
                self.storage.save_recovery_event(
                    event=event,
                    attempts=next_attempt,
                    error=errors,
                    successful_handlers=successful,
                    next_retry=None,
                    status="failed"
                )

                self.retry_events.pop(event_id, None)
                status = "failed"

        else:
            status = "processed"

            if attempts > 0:
                self.storage.complete_recovery(event_id)

            self.retry_events.pop(event_id, None)
            self._remember_event(event_id)

        record = {
            "event_id": event_id,
            "event_type": event["event_type"],
            "conversation_id": event["conversation_id"],
            "priority": event["priority"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "handlers_called": len(results) + len(errors),
            "results": results,
            "errors": errors,
            "status": status,
            "attempts": attempts
        }

        if attempts == 0:
            self.storage.save(record)

        self.history.append(record)

        return deepcopy(record)

    def get_event_statistics(self):
        return self.storage.get_event_statistics()

    def get_failed_events(self, limit=100):
        return self.storage.get_failed_events(limit)

    def get_history(self, conversation_id=None):
        if conversation_id is not None:
            return self.storage.get_history(conversation_id)

        return deepcopy(list(self.history))

    def clear_history(self):
        self.history.clear()
        self.processed_events.clear()
