"""Tool functions and a simple registration registry."""

from __future__ import annotations

import json
from typing import Any, Callable

from .schemas import ToolSpec

REGISTRY: dict[str, ToolSpec] = {}


def register_tool(name: str, description: str, parameters: dict):
    """Decorator that registers a function as a callable tool."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        REGISTRY[name] = ToolSpec(
            name=name,
            description=description,
            parameters=parameters,
            func=func,
        )
        return func

    return decorator


def get_tool_schemas() -> list[dict]:
    return [spec.to_openai_schema() for spec in REGISTRY.values()]


def call_tool(name: str, arguments: Any) -> Any:
    """Execute a registered tool. `arguments` may be a dict or JSON string."""

    spec = REGISTRY.get(name)
    if not spec:
        return {"ok": False, "error": f"Unknown tool: {name}"}
    # if spec is None:
    #     return {"error": f"Unknown tool: {name}"}

    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": f"Invalid JSON arguments: {exc}"}
    # if isinstance(arguments, str):
    #     try:
    #         arguments = json.loads(arguments or "{}")
    #     except json.JSONDecodeError as exc:
    #         return {"error": f"Invalid JSON arguments: {exc}"}

    # if not isinstance(args, dict):
    #     return {"error": "Arguments must be a JSON object"}
    try:
        data = spec.func(**args)
        return {"ok": True, "data": data}
    except Exception as exc:
        return {"ok": False, "error": f"Tool '{name}' failed: {exc}"}
    # try:
    #     return spec.func(**args)
    # except Exception as exc:  # noqa: BLE001 - surface tool errors to the model
    #     return {"ok": False, "error": f"Tool '{name}' failed: {exc}"}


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


@register_tool(
    name="get_weather",
    description="Get a short weather forecast for a city on a given date.",
    parameters={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name, e.g. Tokyo"},
            "date": {"type": "string", "description": "Date, e.g. 2026-04-01"},
        },
        "required": ["city"],
    },
)
def get_weather(city: str, date: str = "today") -> dict:
    key = city.strip().lower()
    forecast = _WEATHER.get(key, "No data, assume mild and pleasant weather")
    return {"city": city, "date": date, "forecast": forecast}


@register_tool(
    name="estimate_budget",
    description="Estimate a trip budget given days, travellers and daily spend.",
    parameters={
        "type": "object",
        "properties": {
            "days": {"type": "integer", "description": "Number of travel days"},
            "travellers": {"type": "integer", "description": "Number of people"},
            "daily_budget": {
                "type": "number",
                "description": "Average spend per person per day (same currency)",
            },
        },
        "required": ["days", "travellers", "daily_budget"],
    },
)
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
