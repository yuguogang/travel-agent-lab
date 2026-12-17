"""Smoke tests that do not require network access."""

from __future__ import annotations

import json
from sre_parse import ASSERT_NOT
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agent import TravelAgent  # noqa: E402
from app.schemas import Message  # noqa: E402
from app.tools import call_tool, get_tool_schemas  # noqa: E402

def test_system_prompt_layers():
    from app.prompts import TRAVEL_ROLE_PROMPT, build_system_prompt
    p = build_system_prompt(TRAVEL_ROLE_PROMPT, context="User likes desert.")
    assert "Operating Rules" in p
    assert "travel planning assistant" in p
    assert "reference data only" in p

def test_tools_registered():
    names = {schema["function"]["name"] for schema in get_tool_schemas()}
    assert {"get_weather", "estimate_budget", "search_places"} <= names


def test_call_tool_with_json_string():
    result = call_tool("estimate_budget", '{"days": 3, "travellers": 2, "daily_budget": 100}')
    assert result["data"]["total"]  == 600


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

class ScriptedFakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def chat(self, messages, tools=None):
        reply = self.replies[self.calls]
        self.calls += 1
        return reply

def _tool_call(call_id, city):
    return SimpleNamespace(
        id=call_id,
        type="function",
        function=SimpleNamespace(
            name="get_weather",
            arguments=json.dumps({"city": city}, ensure_ascii=False),
        ),
    )
  
def test_agent_tool_loop():
    agent = TravelAgent(client=_FakeClient(), max_turns=3)
    result = agent.run("Weather in Tokyo?")
    assert result.answer == "Tokyo is sunny."
    assert result.turns == 2
    assert result.tool_calls_count == 1
    assert any(m.role == "tool" for m in result.messages)

def test_repeated_tool_call_is_blocked():
    fake = ScriptedFakeClient([
        # 第 1 轮：正常工具调用
        SimpleNamespace(content=None, tool_calls=[_tool_call("call_1", "Tokyo")]),
        # 第 2 轮：完全相同的工具调用，应被熔断
        SimpleNamespace(content=None, tool_calls=[_tool_call("call_2", "Tokyo")]),
        # 第 3 轮：最终回答
        SimpleNamespace(content="Tokyo is sunny today.", tool_calls=None),
    ])  
    agent = TravelAgent(client=fake, max_turns=4)
    result = agent.run_once("weather in Tokyo?")

    assert result.tool_calls_count == 1
    tool_msgs = [m for m in result.messages if m.role == "tool"]
    assert len(tool_msgs) == 2
    assert "Repeated identical tool call" in tool_msgs[1].content
    assert result.turns == 3

def test_auto_schema_required_fields():
    schemas = get_tool_schemas()
    weather = next(t for t in schemas if t["function"]["name"] == "get_weather")
    props = weather["function"]["parameters"]["properties"]
    assert "city" in props
    assert "date" in props
    assert "city" in weather["function"]["parameters"].get("required", [])
    assert "date" not in weather["function"]["parameters"].get("required", [])

def test_invalid_tool_arguments_return_error():
    result = call_tool("get_weather", '{"date": "not-an-int"}')
    assert result["ok"] is False
    assert "error" in result

def test_missing_required_argument():
    result = call_tool("get_weather", "{}")
    assert result["ok"] is False