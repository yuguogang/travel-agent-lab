"""Data structures for messages, tools and agent results."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal, Optional

Role = Literal["system", "user", "assistant", "tool"]


@dataclass
class Message:
    """A single chat message, serialisable to the OpenAI chat format."""

    role: Role
    content: Optional[str] = None
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        data: dict[str, Any] = {"role": self.role}
        if self.content is not None:
            data["content"] = self.content
        if self.name:
            data["name"] = self.name
        if self.tool_call_id:
            data["tool_call_id"] = self.tool_call_id
        if self.tool_calls:
            data["tool_calls"] = self.tool_calls
        return data


@dataclass
class ToolSpec:
    """A callable tool plus the JSON schema advertised to the model."""
    name: str
    description: str
    parameters: dict
    func: Callable[..., Any]
    args_model: type | None = None


    def to_openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass
class AgentResult:
    """Outcome of a single agent run."""

    answer: str
    messages: list[Message] = field(default_factory=list)
    turns: int = 0
    tool_calls_count: int = 0
