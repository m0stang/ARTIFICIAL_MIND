from core.state_manager import StateManager

mind = StateManager()

mind.update("emotions", {
    "joy": 80,
    "sadness": 10
})

mind.update("mood", {
    "happiness": 75
})

print(mind.get_all())
