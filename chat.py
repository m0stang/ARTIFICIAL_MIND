import json

from core.mind_controller import MindController


def show_json(title, data):
    print(f"\n===== {title} =====")
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


def main():
    mind = MindController()
    mind.start()

    print("\n================================")
    print("ARTIFICIAL MIND: CONVERSATION MODE")
    print("نور متصلة.")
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
                print("\nنور:", generated.get("text") or "")

                print(
                    "\nEmotion analysis status:",
                    generated.get("emotion_analysis_status")
                )

                raw_model_text = generated.get("raw_model_text")
                if raw_model_text:
                    print("\n===== RAW MODEL OUTPUT =====")
                    print(raw_model_text)

                if generated.get("emotion_analysis_error"):
                    print(
                        "Emotion analysis error:",
                        generated["emotion_analysis_error"]
                    )

                analysis = generated.get("emotion_analysis")
                if analysis is not None:
                    show_json("SEMANTIC EMOTION ANALYSIS", analysis)

                show_json(
                    "APPLIED INFERRED EMOTIONS",
                    generated.get("applied_inferred_emotions", [])
                )

                show_json(
                    "CURRENT EMOTIONS",
                    mind.emotions.get_emotions()
                )

                show_json(
                    "CURRENT MOOD",
                    mind.mood.get_all()
                )

            elif generated.get("skipped"):
                print("\nنور: لم يختر نظام الانتباه معالجة هذا الحدث.")

            else:
                print(
                    "\nMIND ERROR:",
                    generated.get("error", "Unknown error")
                )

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
