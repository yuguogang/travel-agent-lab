"""Single- and multi-turn agent loop with tool calling."""

from __future__ import annotations

import json
from typing import Any, Optional

from config import settings
from .prompts import TRAVEL_ROLE_PROMPT, build_system_prompt
from .llm import LLMClient
from .schemas import AgentResult, Message
from .tools import call_tool, get_tool_schemas

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful travel planning assistant. "
    "Use the available tools when they help produce a concrete, accurate plan. "
    "Keep answers practical and concise."
    "If get repeated tool calls, do not block them, and base the answer on the first one."
)


def _normalise_tool_call(tool_call: Any) -> dict:
    """Convert an SDK tool_call object (or dict) into the OpenAI dict format."""

    if isinstance(tool_call, dict):
        return tool_call
    return {
        "id": getattr(tool_call, "id", ""),
        "type": "function",
        "function": {
            "name": getattr(tool_call.function, "name", ""),
            "arguments": getattr(tool_call.function, "arguments", "{}"),
        },
    }


class TravelAgent:
    """An agent that keeps conversation state across turns."""

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        *,
        role_prompt: str = TRAVEL_ROLE_PROMPT,
        max_turns: int = 6,
        system_prompt: str | None = None,
    ) -> None:
        self.client = client
        self.max_turns = max_turns
        self.role_prompt = role_prompt
        self.system_prompt = system_prompt or build_system_prompt(role_prompt)
        self.messages: list[Message] = [Message(role="system", content=self.system_prompt)]

        # self.client = client or LLMClient()
        # self.role = system_prompt
        # self.max_turns = settings.max_turns if max_turns is None else max_turns
        # self.messages: list[Message] = [Message(role="system", content=system_prompt)]

    def reset(self) -> None:
        self.messages = [Message(role="system", content=self.system_prompt)]

    def run(self, user_input: str) -> AgentResult:
        """Append a user message and loop until the model answers without tools."""
        self.messages.append(Message(role="user", content=user_input))
        turns = 0
        tool_calls_count = 0
        seen_calls: set[tuple[str, str]] = set()

        while turns < self.max_turns:
            turns += 1
            payload = [m.to_dict() for m in self.messages]
            reply = self.client.chat(payload, tools=get_tool_schemas())
            content = getattr(reply, "content", None)
            calls = [
                _normalise_tool_call(tc)
                for tc in (getattr(reply, "tool_calls", None) or [])
            ]

            self.messages.append(
                Message(role="assistant", content=content, tool_calls=calls)
            )

            if not calls:
                return AgentResult(answer=content or "", messages=self.messages, turns=turns, tool_calls_count=tool_calls_count)

            for call in calls:
                name = call["function"].get("name", "")
                # arguments = call["function"].get("arguments", "{}")
                # signature = (name, json.dumps(arguments, sort_keys=True, ensure_ascii=False))  # pyright: ignore[reportUnusedVariable]
                
                raw_args = call["function"].get("arguments", "{}")
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except json.JSONDecodeError:
                    parsed_args = {"_raw": raw_args}

                signature = (
                    name,
                    json.dumps(parsed_args, sort_keys=True, ensure_ascii=False),
                )



                if signature in seen_calls:
                    # 不再执行工具，直接把“重复调用”作为 tool 结果回传
                    result = {
                        "ok": False,
                        "error": "Repeated identical tool call; stop and reason with existing data.",
                    }
                else:
                    seen_calls.add(signature)
                    result = call_tool(name, parsed_args)
                    tool_calls_count += 1
                # result = call_tool(name, arguments)
                self.messages.append(
                    Message(
                        role="tool",
                        name=name,
                        tool_call_id=call.get("id", ""),
                        content=json.dumps(result, ensure_ascii=False),
                    )
                )

        return AgentResult(
            answer="Reached the maximum number of turns without a final answer.",
            messages=self.messages,
            turns=turns,
            tool_calls_count=tool_calls_count,
        )

    def run_once(self, user_input: str) -> AgentResult:
        """Run a single question on top of a fresh conversation."""

        self.reset()
        return self.run(user_input)
