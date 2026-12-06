from core.mind_controller import MindController

def main():
    mind = MindController()
    mind.start()

    print("\n================================")
    print("ARTIFICIAL MIND: CONVERSATION MODE")
    print("Lexi is connected.")
    print("Type /exit to end the conversation.")
    print("================================\n")

    while True:
        try:
            message = input("You: ").strip()

            if not message:
                continue

            if message.lower() in ("/exit", "exit", "quit"):
                print("\nCONVERSATION ENDED")
                break

            result = mind.process_event(
                source="creator",
                content=message,
                priority=90,
                relevance=90
            )

            generated = result.get("generated_response") or {}

            if generated.get("ok"):
                print("\nLexi:", generated.get("text") or "")
            elif generated.get("skipped"):
                print("\nLexi: The mind did not select this event.")
            else:
                print("\nLEXI ERROR:", generated.get("error", "Unknown error"))

            print()

        except KeyboardInterrupt:
            print("\n\nCONVERSATION INTERRUPTED")
            break
        except EOFError:
            break
        except Exception as exc:
            print("\nMIND ERROR:", repr(exc))

if __name__ == "__main__":
    main()
