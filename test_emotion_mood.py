from emotions.emotion_engine import EmotionEngine
from emotions.mood_engine import MoodEngine

emotions = EmotionEngine()
mood = MoodEngine()

emotions.trigger("joy", 80)
emotions.trigger("fear", 60)
emotions.trigger("loneliness", 40)

current_emotions = emotions.get_emotions()

changes = mood.process_emotions(current_emotions)

print("EMOTIONS:")
print(current_emotions)

print("\nMOOD CHANGES:")
print(changes)

print("\nFINAL MOOD:")
print(mood.get_all())
