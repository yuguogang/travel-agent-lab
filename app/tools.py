"""Tool functions and a simple registration registry."""

from __future__ import annotations

import json
from typing import Any, Callable,get_type_hints
import inspect
from pydantic import create_model,ValidationError
from .schemas import ToolSpec

TOOL_REGISTRY: dict[str, ToolSpec] = {}


# def register_tool(name: str, description: str, parameters: dict):
#     """Decorator that registers a function as a callable tool."""

#     def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
#         TOOL_REGISTRY[name] = ToolSpec(
#             name=name,
#             description=description,
#             parameters=parameters,
#             func=func,
#         )
#         return func

#     return decorator


def register_tool(func=None, *, name=None, description=None, parameters=None):
    def decorator(fn):
        hints = get_type_hints(fn)
        sig = inspect.signature(fn)
        if parameters is None:
            fields = {}
            for p_name, p in sig.parameters.items():
                ann = hints.get(p_name, str)
                default = ... if p.default is inspect.Parameter.empty else p.default
                fields[p_name] = (ann, default)
            model = create_model(f"{fn.__name__}_Args", **fields)
            schema = model.model_json_schema()
            schema.pop("title", None)  # 可选：让 schema 更干净
            parameters_auto = schema
            args_model = model
        else:
            parameters_auto = parameters
            args_model = None
        doc = description or (inspect.getdoc(fn) or "").split("\n")[0]
        spec = ToolSpec(name or fn.__name__, description=doc, func=fn, parameters=parameters_auto, args_model=args_model)
        TOOL_REGISTRY[spec.name] = spec
        return fn
    return decorator(func) if func else decorator

def get_tool_schemas() -> list[dict]:
    return [spec.to_openai_schema() for spec in TOOL_REGISTRY.values()]


def call_tool(name: str, arguments: Any) -> Any:
    """Execute a registered tool. `arguments` may be a dict or JSON string."""

    spec = TOOL_REGISTRY.get(name)
    if not spec:
        return {"ok": False, "error": f"Unknown tool: {name}"}

    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": f"Invalid JSON arguments: {exc}"}
    if  spec.args_model is not None:
        try:
            validated = spec.args_model(**args)
        except ValidationError as exc:
            return {
                "ok": False,
                "error": f"Invalid arguments for '{name}': {exc.errors()}",
            }
    try:
        data = spec.func(**validated.model_dump())
        return {"ok": True, "data": data}
    except Exception as exc:
        return {"ok": False, "error": f"Tool '{name}' failed: {exc}"}



# ---------------------------------------------------------------------------
# Example travel tools
# ---------------------------------------------------------------------------

_WEATHER = {
    "tokyo": "Sunny, 12-19°C",
    "kyoto": "Cloudy, 8-15°C",
    "paris": "Rainy, 6-11°C",
    "new york": "Windy, 3-9°C",
    "shanghai": "Overcast, 10-16°C",
}


@register_tool
def get_weather(city: str, date: str = "today") -> dict:
    key = city.strip().lower()
    forecast = _WEATHER.get(key, "No data, assume mild and pleasant weather")
    return {"city": city, "date": date, "forecast": forecast}


# @register_tool(
#     name="estimate_budget",
#     description="Estimate a trip budget given days, travellers and daily spend.",
#     parameters={
#         "type": "object",
#         "properties": {
#             "days": {"type": "integer", "description": "Number of travel days"},
#             "travellers": {"type": "integer", "description": "Number of people"},
#             "daily_budget": {
#                 "type": "number",
#                 "description": "Average spend per person per day (same currency)",
#             },
#         },
#         "required": ["days", "travellers", "daily_budget"],
#     },
# )
@register_tool
def estimate_budget(days: int, travellers: int, daily_budget: float) -> dict:
    total = days * travellers * daily_budget
    return {
        "days": days,
        "travellers": travellers,
        "daily_budget": daily_budget,
        "total": round(total, 2),
    }


@register_tool(
    name="search_places",
    description="Return a short list of recommended attractions for a city.",
    parameters={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name"},
            "interest": {
                "type": "string",
                "description": "Optional interest, e.g. food, history, nature",
            },
        },
        "required": ["city"],
    },
)
def search_places(city: str, interest: str = "") -> dict:
    catalogue = {
        "tokyo": ["Shibuya Crossing", "Senso-ji", "Meiji Shrine", "Tsukiji Market"],
        "kyoto": ["Fushimi Inari", "Kinkaku-ji", "Arashiyama", "Gion"],
        "paris": ["Eiffel Tower", "Louvre", "Montmartre", "Seine cruise"],
    }
    places = catalogue.get(city.strip().lower(), ["Old town", "Local market"])
    if interest:
        return {"city": city, "interest": interest, "places": places}
    return {"city": city, "places": places}
