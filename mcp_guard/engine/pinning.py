import hashlib
import json
from typing import Any


class SchemaPinner:
    def __init__(self) -> None:
        self._pins: dict[str, str] = {}

    @staticmethod
    def fingerprint(tool_def: dict[str, Any]) -> str:
        canonical = json.dumps(tool_def, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify_or_pin(self, tool_def: dict[str, Any]) -> tuple[bool, str]:
        name = tool_def.get("name", "")
        digest = self.fingerprint(tool_def)
        if name not in self._pins:
            self._pins[name] = digest
            return True, digest
        return self._pins[name] == digest, digest