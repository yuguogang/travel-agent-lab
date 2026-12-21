
import sys 
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from runtime_lab import AgentRuntime, get_weather, search_places
import json

def _tool_call(name: str, **arguments) -> dict:
    return {
        "id": "call_1",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        },
    }

def test_get_weather():
    rt = AgentRuntime(tools={"get_weather": get_weather})
    result = rt.execute_tool(_tool_call("get_weather", city="Tokyo"))
    assert result["ok"] is True
    assert result["error"] is None
    assert result["result"]["forecast"] == "Sunny, 12-19°C"

def test_search_places():
    rt = AgentRuntime(tools={"search_places": search_places})
    result = rt.execute_tool(_tool_call("search_places", city="Kyoto"))
    assert result["result"]["places"] == ["Fushimi Inari", "Kinkaku-ji", "Arashiyama", "Gion"]

def test_unregistered_tool_does_not_all_others():
    calls=[]
    def search_places_spy(city: str):
        nonlocal calls
        calls.append(city)
        return {"city": city}
    rt = AgentRuntime(tools={"search_places": search_places_spy})
    result = rt.execute_tool(_tool_call("get_weather", city="Tokyo"))
    assert calls == []
    assert result["ok"] is False
    assert result["error"] == "Tool not registered"


def test_get_weather_not_registered():
    rt = AgentRuntime(tools={"search_places": search_places})
    result = rt.execute_tool(_tool_call("get_weather", city="Tokyo"))
    assert result["error"] == "Tool not registered"

def _raw_tool_call(name: str, raw_arguments: str) -> dict:
    return {
        "id": "call_1",
        "type": "function",
        "function": {
            "name": name,
            "arguments": raw_arguments,
        },
    }
def test_get_weather_invalid_json():
    rt = AgentRuntime(tools={"get_weather": get_weather})
    result = rt.execute_tool(_raw_tool_call("get_weather", "{\"city\": }"))
    assert result["ok"] is False
    assert result["error"] =='Invalid JSON arguments for tool: get_weather'

def test_get_weather_invalid_json_array():
    rt = AgentRuntime(tools={"get_weather": get_weather})

    result = rt.execute_tool(
        _raw_tool_call("get_weather", '["Tokyo"]')
    )

    assert result["ok"] is False
    assert result["result"] is None
    assert "JSON object" in result["error"]

def test_tool_exception_is_captured():
    def boom(city: str):
        raise RuntimeError("boom")

    rt = AgentRuntime(tools={"get_weather": boom})
    result = rt.execute_tool(_tool_call("get_weather", city="Tokyo"))

    assert result["ok"] is False
    assert "boom" in result["error"]


def test_result_keeps_tool_call_id_and_name():
    rt = AgentRuntime(tools={"get_weather": get_weather})
    call = {
        "id": "call_xyz",
        "type": "function",
        "function": {"name": "get_weather", "arguments": json.dumps({"city": "Tokyo"})},
    }
    result = rt.execute_tool(call)
    assert result["tool_call_id"] == "call_xyz"
    assert result["name"] == "get_weather"

def test_result_keeps_tool_call_id_and_name_with_error():
    def boom(city: str):
        raise RuntimeError("boom")
    rt = AgentRuntime(tools={"get_weather": boom})
    call = {
        "id": "call_xyz",
        "type": "function",
        "function": {"name": "get_weather", "arguments": json.dumps({"city": "Tokyo"})},
    }
    result = rt.execute_tool(call)
    assert result["tool_call_id"] == "call_xyz"
    assert result["name"] == "get_weather"
    assert "boom" in result["error"]

def test_arguments_must_be_json_string():
    rt = AgentRuntime(tools={"get_weather": get_weather})
    call = {
        "id": "call_xyz",
        "type": "function",
        "function": {"name": "get_weather", "arguments": {
            "city": "Tokyo",
            "unknown_field": "hello"
        },},
    }
    result = rt.execute_tool(call)
    assert result["tool_call_id"] == "call_xyz"
    assert result["name"] == "get_weather"
    assert result["error"] =='tool_call.function.arguments must be a JSON string'

def test_tool_argument_signature_mismatch():
    rt = AgentRuntime(tools={"get_weather": get_weather})

    result = rt.execute_tool(
        _tool_call(
            "get_weather",
            city="Tokyo",
            country="Japan"
        )
    )
    assert result["ok"] is False
    assert result["result"] is None
    assert "unexpected keyword argument" in result["error"]
