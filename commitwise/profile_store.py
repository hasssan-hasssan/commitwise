"""Persistent local prompt-profile preferences and custom style hints."""
import json
import os
import tempfile
from pathlib import Path
from platformdirs import user_config_path
from commitwise.prompts.profiles import BUILTIN_PROFILES, validate_profile_instruction, validate_profile_name

def get_profile_path() -> Path:
    return Path(user_config_path("CommitWise", appauthor=False, roaming=True)) / "profiles.json"

class ProfileStore:
    def __init__(self, path: Path = None):
        self.path = Path(path) if path else get_profile_path()

    def load(self):
        if not self.path.exists():
            return {"active": "balanced", "custom": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or set(data) != {"active", "custom"} or not isinstance(data["custom"], dict):
                raise ValueError("Invalid profile data.")
            for name, instruction in data["custom"].items():
                validate_profile_name(name)
                validate_profile_instruction(instruction)
            active = data["active"]
            if active not in BUILTIN_PROFILES and active not in data["custom"]:
                raise ValueError("The active prompt profile does not exist.")
            return data
        except (OSError, ValueError) as exc:
            raise ValueError("Unable to load prompt profiles: {}".format(exc)) from exc

    def save(self, data):
        if data["active"] not in BUILTIN_PROFILES and data["active"] not in data["custom"]:
            raise ValueError("The active prompt profile does not exist.")
        for name, instruction in data["custom"].items():
            validate_profile_name(name)
            if name in BUILTIN_PROFILES:
                raise ValueError("Built-in profile names cannot be overwritten.")
            validate_profile_instruction(instruction)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix=".profiles-", dir=str(self.path.parent))
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        if os.name != "nt":
            os.chmod(self.path, 0o600)

    def create(self, name, instruction):
        validate_profile_name(name)
        validate_profile_instruction(instruction)
        data = self.load()
        if name in BUILTIN_PROFILES or name in data["custom"]:
            raise ValueError("A prompt profile with that name already exists.")
        data["custom"][name] = instruction.strip()
        self.save(data)

    def delete(self, name):
        data = self.load()
        if name in BUILTIN_PROFILES:
            raise ValueError("Built-in profiles cannot be deleted.")
        if name not in data["custom"]:
            raise ValueError("Unknown prompt profile: {}".format(name))
        del data["custom"][name]
        if data["active"] == name:
            data["active"] = "balanced"
        self.save(data)

    def use(self, name):
        data = self.load()
        if name not in BUILTIN_PROFILES and name not in data["custom"]:
            raise ValueError("Unknown prompt profile: {}".format(name))
        data["active"] = name
        self.save(data)
