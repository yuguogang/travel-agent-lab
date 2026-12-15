"""Smoke tests that do not require network access."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agent import TravelAgent  # noqa: E402
from app.schemas import Message  # noqa: E402
from app.tools import call_tool, get_tool_schemas  # noqa: E402


def test_tools_registered():
    names = {schema["function"]["name"] for schema in get_tool_schemas()}
    assert {"get_weather", "estimate_budget", "search_places"} <= names


def test_call_tool_with_json_string():
    result = call_tool("estimate_budget", '{"days": 3, "travellers": 2, "daily_budget": 100}')
    assert result["total"] == 600


def test_unknown_tool_returns_error():
    assert "error" in call_tool("does_not_exist", {})


def test_message_to_dict():
    msg = Message(role="user", content="hi")
    assert msg.to_dict() == {"role": "user", "content": "hi"}


class _FakeClient:
    """Returns one tool call, then a final answer."""

    def __init__(self) -> None:
        self.calls = 0

    def chat(self, messages, tools=None, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return SimpleNamespace(
                content=None,
                tool_calls=[
                    SimpleNamespace(
                        id="call_1",
                        function=SimpleNamespace(
                            name="get_weather",
                            arguments=json.dumps({"city": "Tokyo"}),
                        ),
                    )
                ],
            )
        return SimpleNamespace(content="Tokyo is sunny.", tool_calls=None)


def test_agent_tool_loop():
    agent = TravelAgent(client=_FakeClient(), max_turns=3)
    result = agent.run("Weather in Tokyo?")
    assert result.answer == "Tokyo is sunny."
    assert result.turns == 2
    assert any(m.role == "tool" for m in result.messages)
