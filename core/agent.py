import os
import json
from groq import Groq
from core.prompts import SYSTEM_PROMPT, PROFILE_EXTRACTION_PROMPT, SESSION_GOAL_PROMPT
from memory.profile import UserProfile

class YentofiAgent:
    def __init__(self):
        self.client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        self.model = os.environ.get("YENTOFI_MODEL", "llama-3.3-70b-versatile")
        self.profile = UserProfile()
        self.history = []
        self.session_goal = ""

    def _call(self, messages: list, system: str = "") -> str:
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            temperature=0.7,
            max_tokens=1024
        )
        return response.choices[0].message.content.strip()

    def start_session(self, opening_message: str) -> str:
        # Generate session goal based on profile + opening
        goal_prompt = SESSION_GOAL_PROMPT.format(
            user_profile=self.profile.to_string(),
            opening_message=opening_message
        )
        self.session_goal = self._call(
            [{"role": "user", "content": goal_prompt}]
        )

        system = SYSTEM_PROMPT.format(
            user_profile=self.profile.to_string(),
            session_goal=self.session_goal
        )
        self.history.append({"role": "user", "content": opening_message})
        response = self._call(self.history, system=system)
        self.history.append({"role": "assistant", "content": response})
        return response

    def chat(self, user_input: str) -> str:
        self.history.append({"role": "user", "content": user_input})
        system = SYSTEM_PROMPT.format(
            user_profile=self.profile.to_string(),
            session_goal=self.session_goal
        )
        response = self._call(self.history, system=system)
        self.history.append({"role": "assistant", "content": response})
        return response

    def end_session(self):
        """Extract profile updates from session and save."""
        if len(self.history) < 2:
            return
        conversation_text = "\n".join([
            f"{m['role'].upper()}: {m['content']}" for m in self.history
        ])
        extraction_prompt = PROFILE_EXTRACTION_PROMPT.format(
            conversation=conversation_text
        )
        raw = self._call([{"role": "user", "content": extraction_prompt}])
        try:
            raw = raw.strip().lstrip("```json").rstrip("```").strip()
            extracted = json.loads(raw)
            self.profile.update(extracted)
            print("\n[Profile updated and saved.]")
        except json.JSONDecodeError:
            print("\n[Could not parse profile update — skipping.]")
