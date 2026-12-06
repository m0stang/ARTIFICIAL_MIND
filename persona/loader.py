from pathlib import Path
import yaml


class PersonaLoader:

    def __init__(self, data_path="persona/data"):
        self.data_path = Path(data_path)

    def load(self):
        if not self.data_path.exists():
            raise FileNotFoundError(
                f"Persona directory not found: {self.data_path}"
            )

        persona = {}

        for file in self.data_path.rglob("*.yaml"):
            relative_path = file.relative_to(self.data_path)
            key = str(relative_path.with_suffix(""))

            with file.open("r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}

            if not isinstance(data, dict):
                raise ValueError(f"Invalid YAML structure: {file}")

            persona[key] = data

        return persona
