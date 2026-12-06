from persona.loader import PersonaLoader

loader = PersonaLoader()

persona = loader.load()

print("PERSONA LOADED")

for section, data in persona.items():
    print(f"\n[{section}]")
    print(data)
