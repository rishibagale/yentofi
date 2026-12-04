#!/usr/bin/env python3
"""
Yentofi — Adaptive Intelligence Companion
By Rishi Bagale

github.com/rishibagale/yentofi
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence

from dotenv import load_dotenv

from core.agent import ConfigurationError, YentofiAgent, YentofiError
from core.config import DEFAULT_PROFILE_PATH, AgentConfig, is_valid_api_key
from memory.profile import UserProfile


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for Yentofi."""
    parser = argparse.ArgumentParser(description="Yentofi — Adaptive Intelligence Companion")
    parser.add_argument("--voice", action="store_true", help="Use voice input mode")
    parser.add_argument(
        "--duration",
        type=int,
        default=8,
        help="Recording duration in seconds per voice turn (default: 8)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Groq model ID override (default: YENTOFI_MODEL or llama-3.3-70b-versatile)",
    )
    parser.add_argument(
        "--profile",
        type=str,
        default=None,
        help=f"Path to user profile JSON (default: {DEFAULT_PROFILE_PATH})",
    )
    parser.add_argument(
        "--show-profile",
        action="store_true",
        help="Display the current local user profile summary and exit",
    )
    return parser


def check_env() -> bool:
    """Return True if a non-placeholder GROQ_API_KEY is configured."""
    if not is_valid_api_key(os.environ.get("GROQ_API_KEY")):
        print(
            "[ERROR] GROQ_API_KEY is missing or still set to the placeholder value.",
            file=sys.stderr,
        )
        print("Copy .env.example to .env and add your key from: https://console.groq.com")
        return False
    return True


def _send_turn(agent: YentofiAgent, user_input: str) -> str:
    if not agent.history and not agent.session_goal:
        return agent.start_session(user_input)
    return agent.chat(user_input)


def run_text_mode(agent: YentofiAgent) -> None:
    """Run an interactive terminal text session."""
    print("\nYentofi is ready. What's on your mind today?")
    print("(type 'exit' to end session)\n")
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "bye"):
            break
        try:
            response = _send_turn(agent, user_input)
            print(f"\nYentofi: {response}\n")
        except YentofiError as exc:
            print(f"\n[Error] {exc}\n")


def run_voice_mode(agent: YentofiAgent, duration: int = 8) -> None:
    """Run an interactive local-Whisper voice session."""
    from voice.listener import VoiceInputError, VoiceListener

    listener = VoiceListener()
    print(f"\nYentofi voice mode ({duration}s per turn). Press Ctrl+C to end session.")
    while True:
        try:
            user_input = listener.record(duration=duration).strip()
            if not user_input:
                print("[No speech detected — try again.]")
                continue
            print(f"You: {user_input}")
            response = _send_turn(agent, user_input)
            print(f"\nYentofi: {response}\n")
        except KeyboardInterrupt:
            break
        except (VoiceInputError, YentofiError) as exc:
            print(f"\n[Error] {exc}\n")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for Yentofi."""
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.duration <= 0:
        print("[ERROR] --duration must be a positive integer.", file=sys.stderr)
        return 2

    profile_path = args.profile or os.environ.get("YENTOFI_PROFILE_PATH", DEFAULT_PROFILE_PATH)
    if args.show_profile:
        profile = UserProfile(profile_path)
        print(profile.to_string())
        return 0

    if not check_env():
        return 1

    try:
        config = AgentConfig.from_env(model=args.model, profile_path=profile_path)
        agent = YentofiAgent(config=config)
    except (ValueError, ConfigurationError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print("=" * 50)
    print("  YENTOFI")
    print("  Adaptive Intelligence Companion")
    print("  by Rishi Bagale")
    print("=" * 50)
    print(f"  Model: {agent.model}")

    try:
        if args.voice:
            from voice.listener import VoiceInputError

            try:
                run_voice_mode(agent, duration=args.duration)
            except VoiceInputError as exc:
                print(f"[ERROR] {exc}", file=sys.stderr)
                return 1
        else:
            run_text_mode(agent)
    finally:
        print("\nEnding session...")
        try:
            result = agent.end_session()
            if result.get("updated"):
                print("[Profile updated and saved.]")
            elif result.get("reason") == "insufficient_history":
                print("No completed turns to save.")
            else:
                print(f"[Profile update skipped: {result.get('reason')}]")
        except KeyboardInterrupt:
            print("\n[Session save interrupted.]")
        except Exception as exc:
            print(f"\n[Could not save profile: {exc}]")
        print("See you next time.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
