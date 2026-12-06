from core.mind_controller import MindController

mind = MindController()
mind.start()

persona = mind.persona.get_all()

print("\n=== PERSONA INTEGRATION TEST ===")

for section, data in persona.items():
    print(f"{section}: LOADED")

print("\nTOTAL SECTIONS:", len(persona))

print("\n=== CREATOR BOND TEST ===")

bond = persona["creator_bond/bond"]["creator_bond"]

print("Attachment:", bond["attachment"]["strength"])
print("Love:", bond["affection"]["love"])
print("Separation:", bond["separation"]["emotional_distress"])
print("Reunion:", bond["reunion"]["relief"])

print("\n=== CENTRAL STATE TEST ===")

state = mind.get_state()
print("Persona sections:", len(state["persona"]))

mind.stop()
