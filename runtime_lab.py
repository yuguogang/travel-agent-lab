from typing import Callable, Any
import json
import inspect
_WEATHER = {
    "tokyo": "Sunny, 12-19°C",
    "kyoto": "Cloudy, 8-15°C",
    "paris": "Rainy, 6-11°C",
    "new york": "Windy, 3-9°C",
    "shanghai": "Overcast, 10-16°C",
}
def get_weather( city: str, date: str = "today") -> dict:
        key = city.strip().lower()
        forecast = _WEATHER.get(key, "No data, assume mild and pleasant weather")
        return {"city": city, "date": date, "forecast": forecast}

def search_places( city: str, interest: str = "") -> dict:
        catalogue = {
            "tokyo": ["Shibuya Crossing", "Senso-ji", "Meiji Shrine", "Tsukiji Market"],
            "kyoto": ["Fushimi Inari", "Kinkaku-ji", "Arashiyama", "Gion"],
            "paris": ["Eiffel Tower", "Louvre", "Montmartre", "Seine cruise"],
        }
        places = catalogue.get(city.strip().lower(), ["Old town", "Local market"])
        if interest:
            return {"city": city, "interest": interest, "places": places}
        else:
            return {"city": city, "places": places}
def _error(call_id: str, name: str, message: str) -> dict:
        return {
            "tool_call_id": call_id,
            "name": name,
            "ok": False,
            "result": None,
            "error": message,
        }        
class AgentRuntime:
    tools: dict[str, Callable[..., Any]] 
    def __init__(self, tools: dict[str, Callable[..., Any]]|None=None):
        self.tools = tools if tools is not None else {}
            

    def execute_tool(self, tool_call: dict) -> dict:
        if not isinstance(tool_call, dict):
            return _error("", "", "tool_call must be a dict")

        call_id = tool_call.get("id")
        if not isinstance(call_id, str) or not call_id:
            return _error("", "", "tool_call.id must be a non-empty string")

        function = tool_call.get("function")
        if not isinstance(function, dict):
            return _error(call_id, "", "tool_call.function must be a dict")

        tool_name = function.get("name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            return _error(call_id, "", "tool_call.function.name must be a non-empty string")

        raw_args = function.get("arguments")
        if not isinstance(raw_args, str):
            return _error(call_id, tool_name, "tool_call.function.arguments must be a JSON string")

        try:
            arguments = json.loads(raw_args)
        except json.JSONDecodeError:
            return _error(call_id, tool_name, f"Invalid JSON arguments for tool: {tool_name}")

        if not isinstance(arguments, dict):
            return _error(call_id, tool_name, "arguments must be a JSON object")

        tool = self.tools.get(tool_name)
        if tool is None:
            return _error(call_id, tool_name, "Tool not registered")

        sig = inspect.signature(tool)
        try:
            sig.bind(**arguments)
        except TypeError as exc:
            return _error(call_id, tool_name, str(exc))

        try:
            data = tool(**arguments)
        except Exception as exc:
            return _error(call_id, tool_name, str(exc))

        return {
            "tool_call_id": call_id,
            "name": tool_name,
            "ok": True,
            "result": data,
            "error": None,
        }
    # def execute_tool(self, tool_call: dict) -> dict:
    #     id = tool_call["id"]
    #     tool_name = tool_call["function"]["name"]
    #     tool = self.tools.get(tool_name)
    #     if tool is None:
    #         return {
    #         "tool_call_id": id,
    #         "name": tool_name,
    #         "ok": False,
    #         "result": None,
    #         "error": "Tool not registered",
    #     }

    #     try:
    #         arguments = json.loads(tool_call["function"]["arguments"])
    #         if not isinstance(arguments, dict):
    #             return {"tool_call_id": id, "name": tool_name, "ok": False,
    #                     "result": None, "error": "arguments must be a JSON object"}
    #     except json.JSONDecodeError as e:
    #         return {"tool_call_id": id,
    #          "name": tool_name, 
    #          "ok": False, 
    #          "result": None, 
    #          "error": f"Invalid JSON arguments for tool: {tool_name}"}

    #     print(f"Registered tool: {tool_name}, arguments is valid: {arguments}\n")

    #     try:
    #         data = tool(**arguments)
    #     except Exception as e:
    #         return {"tool_call_id": id,
    #          "name": tool_name, 
    #          "ok": False, 
    #          "result": None, 
    #          "error": str(e)}
        
    #     return {"tool_call_id": id, 
    #         "name": tool_name, 
    #         "ok": True, 
    #         "result": data, 
    #         "error": None}

def main() -> None:
    runtime = AgentRuntime(tools={"search_places": search_places, "get_weather": get_weather})
    print(f"Travel agent ready . Type 'exit' to quit.\n")
