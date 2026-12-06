from core.mind_controller import MindController

mind = MindController()
mind.start()

mind.emotions.trigger("joy", 80)
mind.emotions.trigger("fear", 60)
mind.emotions.trigger("loneliness", 40)

result = mind.process_emotions()

print("\n=== CENTRAL EMOTION TEST ===")
print("Emotions:", result["emotions"])
print("Mood:", result["mood"])

state = mind.get_state()

print("\n=== STATE MANAGER TEST ===")
print("Emotions stored:", len(state["emotions"]))
print("Mood stored:", state["mood"]["mood"])

mind.stop()
