from datetime import datetime, timezone, timedelta
from collections import deque, OrderedDict
from uuid import uuid4
from copy import deepcopy
import threading
import json

from database.event_storage import EventStorage


class TriggerEngine:

    MAX_RETRIES = 2
    RETRY_DELAYS = (5, 15)

    def __init__(self):
        self.handlers = {}
        self.handler_ids = {}
        self.handler_pass_event_id = {}
        self.history = deque(maxlen=1000)
        self.processed_events = OrderedDict()
        self.max_processed_events = 5000

        self.storage = EventStorage()
        self.storage.initialize_recovery()
        self.storage.initialize_queue()


        self.retry_events = {}
        self._restore_recovery()

    def register(
        self, event_type, handler, handler_id=None,
        pass_event_id=False
    ):
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError("Invalid event type")

        if not callable(handler):
            raise TypeError("Handler must be callable")
        if not isinstance(pass_event_id, bool):
            raise TypeError("pass_event_id must be boolean")

        if handler_id is None:
            module = getattr(handler, "__module__", "unknown")
            name = getattr(
                handler, "__qualname__",
                getattr(handler, "__name__", type(handler).__name__)
            )
            handler_id = f"{module}:{name}"

        if not isinstance(handler_id, str) or not handler_id.strip():
            raise ValueError("Invalid handler ID")

        ids = self.handler_ids.setdefault(event_type, {})

        if handler_id in ids.values():
            raise ValueError(
                f"Duplicate handler ID for {event_type}: {handler_id}"
            )

        self.handlers.setdefault(event_type, []).append(handler)
        ids[id(handler)] = handler_id
        self.handler_pass_event_id[id(handler)] = pass_event_id

    def unregister(self, event_type, handler):
        handlers = self.handlers.get(event_type, [])

        for registered in list(handlers):
            if registered == handler:
                handlers.remove(registered)
                self.handler_ids.get(event_type, {}).pop(
                    id(registered), None
                )
                self.handler_pass_event_id.pop(id(registered), None)
                break

    def _get_handler_id(self, event_type, handler):
        handler_id = self.handler_ids.get(event_type, {}).get(id(handler))

        if handler_id is None:
            raise RuntimeError(
                f"Handler has no registered stable ID: {event_type}"
            )

        return handler_id

    def _normalize_successful_handlers(self, event_type, values):
        handlers = self.handlers.get(event_type, [])
        normalized = []

        for value in values:
            if isinstance(value, bool):
                raise ValueError("Invalid successful handler reference")

            if isinstance(value, int):
                if value < 0 or value >= len(handlers):
                    raise ValueError(
                        f"Legacy handler index is out of range: {value}"
                    )

                value = self._get_handler_id(event_type, handlers[value])

            elif not isinstance(value, str):
                raise ValueError("Invalid successful handler reference")

            if value not in normalized:
                normalized.append(value)

        return normalized

    def _remember_event(self, event_id):
        self.processed_events[event_id] = True

        while len(self.processed_events) > self.max_processed_events:
            self.processed_events.popitem(last=False)

    def retry_failed_event(self, event_id):
        state = self.storage.get_recovery_state(event_id)

        if state is None or state.get("status") != "failed":
            return {"status": "not_failed", "event_id": event_id}

        restored_state = self._recovery_row_to_state(state)
        if restored_state is None:
            return {
                "status": "invalid_recovery",
                "event_id": event_id
            }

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

        self._restore_recovery()

        return {
            "status": "requeued",
            "event_id": event_id
        }

    def _recovery_row_to_state(self, row):
        try:
            event_id = row["event_id"]
            event_type = row["event_type"]
            conversation_id = row["conversation_id"]
            priority = row["priority"]
            attempts = row["attempts"]

            if not isinstance(event_id, str) or not event_id.strip():
                raise ValueError("Invalid recovery event ID")

            if not isinstance(event_type, str) or not event_type.strip():
                raise ValueError("Invalid recovery event type")

            if not isinstance(conversation_id, str) or not conversation_id.strip():
                raise ValueError("Invalid recovery conversation ID")

            if (
                not isinstance(priority, int)
                or isinstance(priority, bool)
                or not 1 <= priority <= 10
            ):
                raise ValueError("Invalid recovery priority")

            if (
                not isinstance(attempts, int)
                or isinstance(attempts, bool)
                or attempts < 0
            ):
                raise ValueError("Invalid recovery attempts")

            payload = json.loads(row["payload"])
            successful = json.loads(
                row["successful_handlers"] or "[]"
            )

            if not isinstance(payload, dict):
                raise ValueError("Recovery payload must be a dictionary")

            if not isinstance(successful, list):
                raise ValueError("Recovery successful_handlers must be a list")

            return {
                "event": {
                    "event_id": event_id,
                    "event_type": event_type,
                    "conversation_id": conversation_id,
                    "priority": priority,
                    "payload": payload
                },
                "attempts": attempts,
                "successful_handlers": successful
            }

        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return None

    def _restore_recovery(self):
        for row in self.storage.get_pending_recovery_events():
            state = self._recovery_row_to_state(row)

            if state is None:
                continue

            event_id = state["event"]["event_id"]
            self.retry_events[event_id] = state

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
        claim_token = event["claim_token"]
        recovery = self.storage.get_recovery_state(event_id)
        is_retry = (
            recovery is not None
            and recovery.get("status") == "pending"
        )

        stop_heartbeat = threading.Event()
        lease_lost = threading.Event()

        def heartbeat():
            while not stop_heartbeat.wait(60):
                try:
                    renewed = self.storage.renew_queued_event(
                        event_id, claim_token
                    )
                    if not renewed:
                        lease_lost.set()
                        return
                except Exception:
                    lease_lost.set()
                    return

        heartbeat_thread = threading.Thread(
            target=heartbeat,
            name=f"event-lease-{event_id}",
            daemon=True
        )

        heartbeat_thread.start()

        try:
            if is_retry:
                result = self._process_retry(
                    event, claim_token, lease_lost
                )
            else:
                result = self._execute_event(
                    event,
                    0,
                    [],
                    claim_token=claim_token,
                    lease_lost=lease_lost
                )

            if result is None:
                released = self.storage.release_queued_event(
                    event_id, claim_token
                )

                return {
                    "event_id": event_id,
                    "status": (
                        "recovery_state_missing"
                        if released
                        else "lease_lost"
                    )
                }


            if result.get("status") == "no_handlers":
                released = self.storage.release_queued_event(
                    event_id, claim_token
                )
                if not released:
                    return {
                        "event_id": event_id,
                        "status": "lease_lost"
                    }
            return result

        except Exception:
            try:
                self.storage.release_queued_event(
                    event_id, claim_token
                )
            except Exception:
                pass
            raise

        finally:
            stop_heartbeat.set()
            heartbeat_thread.join()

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
            row = pending.get(event_id)

            if row is None:
                self.retry_events.pop(event_id, None)
                continue

            state = self._recovery_row_to_state(row)

            if state is None:
                self.retry_events.pop(event_id, None)
                self.storage.quarantine_pending_recovery(
                    event_id,
                    "Invalid recovery record; automatic retry stopped."
                )
                continue

            self.retry_events[event_id] = state

            self.storage.enqueue_event(
                deepcopy(state["event"])
            )


    def _process_retry(
        self, event, claim_token=None, lease_lost=None
    ):
        event_id = event["event_id"]
        row = self.storage.get_recovery_state(event_id)

        if row is None or row.get("status") != "pending":
            self.retry_events.pop(event_id, None)
            outcome = self.storage.discard_queued_recovery(
                event_id, claim_token
            )
            return {
                "event_id": event_id,
                "status": outcome if outcome else "lease_lost"
            }

        state = self._recovery_row_to_state(row)

        if state is None:
            self.retry_events.pop(event_id, None)
            outcome = self.storage.discard_queued_recovery(
                event_id,
                claim_token,
                error="Invalid recovery record; automatic retry stopped."
            )
            return {
                "event_id": event_id,
                "status": outcome if outcome else "lease_lost"
            }

        self.retry_events[event_id] = state

        return self._execute_event(
            event,
            state["attempts"],
            state["successful_handlers"],
            claim_token=claim_token,
            lease_lost=lease_lost
        )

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
            return {
                "event_id": event_id,
                "status": "retry_pending",
                "message": "Retry must be processed through the queue"
            }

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

    def _execute_event(
        self, event, attempts, successful_handlers,
        claim_token=None, lease_lost=None
    ):
        event_id = event["event_id"]
        results = []
        errors = []
        handlers = self.handlers.get(event["event_type"], [])
        successful = self._normalize_successful_handlers(
            event["event_type"], successful_handlers
        )

        if not handlers:
            return {
                "event_id": event_id,
                "event_type": event["event_type"],
                "status": "no_handlers",
                "attempts": attempts
            }

        for index, handler in enumerate(handlers):
            handler_id = self._get_handler_id(
                event["event_type"], handler
            )

            if handler_id in successful:
                continue

            if lease_lost is not None and lease_lost.is_set():
                raise RuntimeError(
                    f"Event claim lost before handler execution: {event_id}"
                )

            try:
                payload = deepcopy(event["payload"])
                if self.handler_pass_event_id.get(id(handler), False):
                    result = handler(payload, event_id=event["event_id"])
                else:
                    result = handler(payload)

            except Exception as error:
                errors.append({
                    "handler": index,
                    "handler_id": handler_id,
                    "error": str(error)
                })

            else:
                if lease_lost is not None and lease_lost.is_set():
                    raise RuntimeError(
                        f"Event claim lost during handler execution: {event_id}"
                    )

                results.append({
                    "handler": index,
                    "handler_id": handler_id,
                    "status": "success",
                    "result": result
                })

                successful.append(handler_id)

                # Persist progress outside the handler exception block.
                saved_progress = self.storage.save_recovery_event(
                    event=event,
                    attempts=attempts,
                    error=[],
                    successful_handlers=successful,
                    next_retry=datetime.now(timezone.utc).isoformat(),
                    claim_token=claim_token
                )
                if not saved_progress:
                    raise RuntimeError(
                        f"Lost event claim while saving progress: {event_id}"
                    )

        if errors:
            next_attempt = attempts + 1

            if next_attempt <= self.MAX_RETRIES:
                delay = self.RETRY_DELAYS[attempts]
                next_retry = (
                    datetime.now(timezone.utc)
                    + timedelta(seconds=delay)
                ).isoformat()

                saved_progress = self.storage.save_recovery_event(
                    event=event,
                    attempts=next_attempt,
                    error=errors,
                    successful_handlers=successful,
                    next_retry=next_retry,
                    claim_token=claim_token
                )
                if not saved_progress:
                    raise RuntimeError(
                        f"Lost event claim while saving retry: {event_id}"
                    )

                self.retry_events[event_id] = {
                    "event": deepcopy(event),
                    "attempts": next_attempt,
                    "successful_handlers": successful
                }

                status = "partial" if successful else "retry_pending"
            else:
                saved_progress = self.storage.save_recovery_event(
                    event=event,
                    attempts=next_attempt,
                    error=errors,
                    successful_handlers=successful,
                    next_retry=None,
                    status="failed",
                    claim_token=claim_token
                )
                if not saved_progress:
                    raise RuntimeError(
                        f"Lost event claim while saving failure: {event_id}"
                    )

                self.retry_events.pop(event_id, None)
                status = "failed"

        else:
            status = "processed"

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

        if claim_token is not None:
            finalized = self.storage.finalize_queued_event(
                record, claim_token
            )
            if not finalized:
                raise RuntimeError(
                    f"Failed to finalize claimed event: {event_id}"
                )
        else:
            finalized = self.storage.finalize_direct_event(record)

            if not finalized:
                raise RuntimeError(
                    f"Failed to atomically finalize direct event: {event_id}"
                )

        if status == "processed":
            self.retry_events.pop(event_id, None)
            self._remember_event(event_id)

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
