#!/usr/bin/env python3
"""
Yentofi — Adaptive Intelligence Companion
By Rishi Bagale

github.com/rishibagale/yentofi
"""

import os
import sys
import argparse
from dotenv import load_dotenv
from core.agent import YentofiAgent

load_dotenv()

def check_env():
    if not os.environ.get("GROQ_API_KEY"):
        print("[ERROR] GROQ_API_KEY not set. Copy .env.example to .env and add your key.")
        print("Get a free key at: https://console.groq.com")
        sys.exit(1)

def run_text_mode(agent: YentofiAgent):
    print("\nYentofi is ready. What's on your mind today?")
    print("(type 'exit' to end session)\n")
    first = True
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "bye"):
            break
        if first:
            response = agent.start_session(user_input)
            first = False
        else:
            response = agent.chat(user_input)
        print(f"\nYentofi: {response}\n")

def run_voice_mode(agent: YentofiAgent):
    from voice.listener import VoiceListener
    listener = VoiceListener()
    print("\nYentofi voice mode. Press Ctrl+C to end session.")
    first = True
    while True:
        try:
            user_input = listener.record(duration=8)
            if not user_input:
                continue
            print(f"You: {user_input}")
            if first:
                response = agent.start_session(user_input)
                first = False
            else:
                response = agent.chat(user_input)
            print(f"\nYentofi: {response}\n")
        except KeyboardInterrupt:
            break

def main():
    parser = argparse.ArgumentParser(description="Yentofi — Adaptive Intelligence Companion")
    parser.add_argument("--voice", action="store_true", help="Use voice input mode")
    args = parser.parse_args()

    check_env()
    agent = YentofiAgent()

    print("=" * 50)
    print("  YENTOFI")
    print("  Adaptive Intelligence Companion")
    print("  by Rishi Bagale")
    print("=" * 50)

    try:
        if args.voice:
            run_voice_mode(agent)
        else:
            run_text_mode(agent)
    finally:
        print("\nEnding session...")
        agent.end_session()
        print("Session saved. See you next time.")

if __name__ == "__main__":
    main()
