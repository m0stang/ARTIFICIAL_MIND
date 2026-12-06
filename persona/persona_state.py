from copy import deepcopy
import hashlib
import json


class PersonaState:
    def __init__(self, data=None):
        self._data = {}
        self._locked = False
        self._fingerprint = None

        if data is not None:
            self.load_data(data)

    def _create_fingerprint(self):
        serialized = json.dumps(
            self._data,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":")
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def load_data(self, data):
        if not isinstance(data, dict):
            raise TypeError("Persona data must be a dictionary")

        if self._locked:
            self.verify_integrity()

            if data == self._data:
                return

            raise PermissionError(
                "Core personality is locked. Creator authorization required."
            )

        self._data = deepcopy(data)

    def lock(self):
        self._fingerprint = self._create_fingerprint()
        self._locked = True

    def verify_integrity(self):
        if not self._locked:
            return True

        current = self._create_fingerprint()

        if current != self._fingerprint:
            raise RuntimeError(
                "PERSONALITY INTEGRITY VIOLATION"
            )

        return True

    @property
    def is_locked(self):
        return self._locked

    @property
    def data(self):
        self.verify_integrity()
        return deepcopy(self._data)

    def get(self, section):
        self.verify_integrity()
        return deepcopy(self._data.get(section, {}))

    def get_all(self):
        self.verify_integrity()
        return deepcopy(self._data)
