import argparse

from core.trigger_engine import TriggerEngine


def main():
    parser = argparse.ArgumentParser(
        description="Artificial Mind Event Administration"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    subparsers.add_parser("stats")
    subparsers.add_parser("failed")

    retry_parser = subparsers.add_parser("retry")
    retry_parser.add_argument("event_id")

    args = parser.parse_args()
    engine = TriggerEngine()

    try:
        if args.command == "stats":
            stats = engine.get_event_statistics()

            print("\n=== EVENT STATISTICS ===")
            for status, count in stats.items():
                print(f"{status.upper():12}: {count}")

        elif args.command == "failed":
            events = engine.get_failed_events()

            print("\n=== DEAD LETTER QUEUE ===")

            if not events:
                print("No failed events.")
            else:
                for event in events:
                    print(f"\nEvent ID: {event['event_id']}")
                    print(f"Type: {event['event_type']}")
                    print(f"Attempts: {event['attempts']}")
                    print(f"Error: {event['last_error']}")

        elif args.command == "retry":
            result = engine.retry_failed_event(args.event_id)

            print("\n=== MANUAL RETRY ===")
            print(f"Event ID: {result['event_id']}")
            print(f"Status: {result['status']}")

    finally:
        engine.storage.close()


if __name__ == "__main__":
    main()
