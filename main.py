import time
from datetime import datetime
from core.mind_controller import MindController


UPDATE_INTERVAL = 300
RECONNECTION_INTERVAL = 600
QUEUE_INTERVAL = 0.5


def main():
    mind = MindController()
    mind.start()

    next_update = time.monotonic()
    next_reconnection_update = time.monotonic()

    print("UPDATE LOOP: ACTIVE")
    print("EVENT QUEUE: ACTIVE")
    print("QUEUE POLLING: 0.5s")

    try:
        while mind.running:
            result = mind.process_trigger_queue()

            if result is not None:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] "
                    f"EVENT: {result.get('event_type')} | "
                    f"STATUS: {result.get('status')}"
                )

            now = time.monotonic()

            if now >= next_update:
                mind.update_absence()
                mind.process_emotions()

                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] "
                    f"UPDATE COMPLETE | "
                    f"Active emotions: "
                    f"{len(mind.emotions.get_emotions())}"
                )

                next_update = now + UPDATE_INTERVAL

            if now >= next_reconnection_update:
                mind.advance_reconnection()
                next_reconnection_update = now + RECONNECTION_INTERVAL

            time.sleep(QUEUE_INTERVAL)

    except KeyboardInterrupt:
        print("\nShutting down...")

    finally:
        mind.stop()


if __name__ == "__main__":
    main()
