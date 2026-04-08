import json
import os
from datetime import datetime

DEFAULT_PROFILE = {
    "name": "",
    "interests": [],
    "knowledge_domains": {},
    "thinking_patterns": [],
    "current_goals": [],
    "knowledge_gaps": [],
    "learning_style": "",
    "session_count": 0,
    "last_updated": ""
}

class UserProfile:
    def __init__(self, profile_path: str = "memory/user_profile.json"):
        self.profile_path = profile_path
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.profile_path):
            with open(self.profile_path, "r") as f:
                return json.load(f)
        return DEFAULT_PROFILE.copy()

    def save(self):
        os.makedirs(os.path.dirname(self.profile_path), exist_ok=True)
        self.data["last_updated"] = datetime.now().isoformat()
        with open(self.profile_path, "w") as f:
            json.dump(self.data, f, indent=2)

    def update(self, extracted: dict):
        for key, value in extracted.items():
            if key == "knowledge_domains" and isinstance(value, dict):
                self.data["knowledge_domains"].update(value)
            elif isinstance(value, list) and key in self.data:
                existing = set(self.data[key])
                self.data[key] = list(existing.union(set(value)))
            elif value:
                self.data[key] = value
        self.data["session_count"] += 1
        self.save()

    def to_string(self) -> str:
        if not any([self.data["interests"], self.data["knowledge_domains"]]):
            return "New user — no profile yet. Start fresh."
        lines = []
        if self.data["name"]:
            lines.append(f"Name: {self.data['name']}")
        if self.data["interests"]:
            lines.append(f"Interests: {', '.join(self.data['interests'])}")
        if self.data["knowledge_domains"]:
            domains = ", ".join([f"{k} ({v})" for k, v in self.data["knowledge_domains"].items()])
            lines.append(f"Knowledge: {domains}")
        if self.data["current_goals"]:
            lines.append(f"Goals: {', '.join(self.data['current_goals'])}")
        if self.data["knowledge_gaps"]:
            lines.append(f"Gaps to explore: {', '.join(self.data['knowledge_gaps'])}")
        if self.data["learning_style"]:
            lines.append(f"Learning style: {self.data['learning_style']}")
        lines.append(f"Sessions completed: {self.data['session_count']}")
        return "\n".join(lines)
