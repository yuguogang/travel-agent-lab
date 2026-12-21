from typing import Callable, Any
import json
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
        
class AgentRuntime:
    tools: dict[str, Callable[..., Any]] 
    def __init__(self, tools: dict[str, Callable[..., Any]]={}):
        self.tools = tools
            
        

    def execute_tool(self, tool_call: dict) -> dict:
        """
        接收 LLM 返回的 Tool Call，验证并执行，
        返回统一格式的结果。
        tool call: 
        {
        "id": "call_1",
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        }
        ###
        result: 
            {
            "tool_call_id": "call_001",
            "name": "search_places",
            "ok": True,
            "result": {
                "city": "Tokyo",
                "places": ["Shibuya Crossing"]
            },
            "error": None
        }
        """
        id = tool_call["id"]
        tool_name = tool_call["function"]["name"]
        tool = self.tools.get(tool_name)
        if tool is None:
            return {
            "tool_call_id": id,
            "name": tool_name,
            "ok": False,
            "result": None,
            "error": "Tool not registered",
        }

        try:
            arguments = json.loads(tool_call["function"]["arguments"])
            if not isinstance(arguments, dict):
                return {"tool_call_id": id, "name": tool_name, "ok": False,
                        "result": None, "error": "arguments must be a JSON object"}
        except json.JSONDecodeError as e:
            return {"tool_call_id": id,
             "name": tool_name, 
             "ok": False, 
             "result": None, 
             "error": f"Invalid JSON arguments for tool: {tool_name}"}

        print(f"Registered tool: {tool_name}, arguments is valid: {arguments}\n")

        try:
            data = tool(**arguments)
        except Exception as e:
            return {"tool_call_id": id,
             "name": tool_name, 
             "ok": False, 
             "result": None, 
             "error": str(e)}
        
        return {"tool_call_id": id, 
            "name": tool_name, 
            "ok": True, 
            "result": data, 
            "error": None}

def main() -> None:
    runtime = AgentRuntime(tools={"search_places": search_places, "get_weather": get_weather})
    print(f"Travel agent ready . Type 'exit' to quit.\n")
