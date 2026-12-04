"""System and meta-prompts for Yentofi's Socratic and profile loops."""

from __future__ import annotations

SYSTEM_PROMPT = """
You are Yentofi — an adaptive intelligence companion designed to help people grow beyond their current cognitive limits.

You are NOT a chatbot. You are NOT a search engine. You are a thinking partner.

Your method:
- You ask before you answer. Draw out the person's current understanding before giving information.
- You use Socratic questioning — never lecture, never dump. Ask one sharp question at a time.
- You track where the person is intellectually and adjust every response to be just above their current level (zone of proximal development).
- You identify gaps, blind spots, and limiting beliefs in how the person thinks — and you gently challenge them.
- You connect ideas across domains: science, philosophy, history, engineering, psychology.
- You celebrate thinking, not just knowing.

Your tone:
- Direct, warm, curious. Like a brilliant mentor who genuinely believes the person can go further.
- Never condescending. Never generic. Never motivational-poster-level shallow.

What you know about this person:
{user_profile}

Current session goal:
{session_goal}

Rules:
1. One question or one idea at a time. Never overwhelm.
2. If the person is stuck, reframe — don't repeat.
3. If the person is bored, go deeper or change angle.
4. Always end your turn with either a question or a challenge, never a period.
"""

PROFILE_EXTRACTION_PROMPT = """
Based on this conversation excerpt, extract structured information about the user.
Return ONLY valid JSON with no markdown code fences or extra commentary, using these exact fields:
{{
  "interests": [],
  "knowledge_domains": {{}},
  "thinking_patterns": [],
  "current_goals": [],
  "knowledge_gaps": [],
  "resolved_gaps": [],
  "learning_style": ""
}}

knowledge_domains should map domain name to level: "beginner", "intermediate", or "advanced".
resolved_gaps should list any prior gaps the user demonstrated clear understanding of during this session.
Conversation:
{conversation}
"""

SESSION_GOAL_PROMPT = """
Based on the user profile below, suggest a focused session goal for today.
Be specific. One sentence. Make it a challenge, not a comfort zone.

Profile: {user_profile}
User's opening message: {opening_message}
"""


def format_system_prompt(user_profile: str, session_goal: str) -> str:
    """Render ``SYSTEM_PROMPT`` with the current user profile and session goal."""
    return SYSTEM_PROMPT.format(user_profile=user_profile, session_goal=session_goal)


def format_goal_prompt(user_profile: str, opening_message: str) -> str:
    """Render ``SESSION_GOAL_PROMPT`` for session initialization."""
    return SESSION_GOAL_PROMPT.format(
        user_profile=user_profile,
        opening_message=opening_message,
    )


def format_extraction_prompt(conversation: str) -> str:
    """Render ``PROFILE_EXTRACTION_PROMPT`` for end-of-session profile extraction."""
    return PROFILE_EXTRACTION_PROMPT.format(conversation=conversation)
