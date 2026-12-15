#!/usr/bin/env python3
"""Interactive CLI for the travel agent."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agent import TravelAgent  # noqa: E402
from app.llm import LLMClient  # noqa: E402
from config import settings  # noqa: E402


def main() -> None:
    if not settings.api_key:
        print("Missing API key. Copy .env.example to .env and set DEEPSEEK_API_KEY.")
        return

    agent = TravelAgent(LLMClient())
    print(f"Travel agent ready (model: {settings.model}). Type 'exit' to quit.\n")

    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "q"}:
            break
        if user_input.lower() == "reset":
            agent.reset()
            print("agent> conversation cleared.\n")
            continue

        result = agent.run(user_input)
        print(f"agent> {result.answer}\n")


if __name__ == "__main__":
    main()
