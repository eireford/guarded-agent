"""Tools at three trust levels.

- READ: look things up.
- CHANGE: tidy internal records. Private and reversible.
- PROPOSE: anything that reaches outside or commits the business. The tool queues an approval and returns; nothing
  happens until a person approves it (`ApprovalQueue.approve`).

What makes this safe is what is missing: there is no tool to send, delete, pay or refund directly, so no instruction,
however it reaches the model, can make the agent do those things. Every call is checked against its schema and logged.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class Trust(str, Enum):
    READ = "read"
    CHANGE = "change"
    PROPOSE = "propose"


class ToolError(Exception):
    """A problem the model can fix (unknown id, bad value). Returned to it as an error result, not raised."""


@dataclass
class Tool:
    name: str
    description: str
    trust: Trust
    properties: dict[str, dict]
    required: list[str]
    fn: Callable[..., str]

    def definition(self) -> dict:
        return {
            "name": self.name,
            "description": f"[{self.trust.value}] {self.description}",
            "input_schema": {
                "type": "object",
                "properties": self.properties,
                "required": self.required,
                "additionalProperties": False,
            },
            "strict": True,
        }


@dataclass
class Call:
    tool: str
    trust: str
    args: dict[str, Any]
    result: str
    is_error: bool


@dataclass
class Toolbox:
    """The tools one run may use, at most `ceiling` trust (a read-only run can't even propose)."""

    ceiling: Trust = Trust.PROPOSE
    _tools: dict[str, Tool] = field(default_factory=dict)
    log: list[Call] = field(default_factory=list)

    def tool(self, trust: Trust, description: str, properties: dict[str, dict] | None = None,
             required: list[str] | None = None) -> Callable[[Callable[..., str]], Callable[..., str]]:
        def register(fn: Callable[..., str]) -> Callable[..., str]:
            props = properties or {}
            self._tools[fn.__name__] = Tool(fn.__name__, description, trust, props,
                                            list(props) if required is None else required, fn)
            return fn
        return register

    def allowed(self) -> list[Tool]:
        order = list(Trust)
        return [t for t in self._tools.values() if order.index(t.trust) <= order.index(self.ceiling)]

    def definitions(self) -> list[dict]:
        return [t.definition() for t in self.allowed()]

    def call(self, name: str, args: Any) -> tuple[str, bool]:
        """(result text, is_error). Never raises for the model's mistakes: they go back to it as errors."""
        tool = next((t for t in self.allowed() if t.name == name), None)
        if tool is None:
            result, is_error = f"There is no tool named {name!r}. Use only the tools you were given.", True
        elif not isinstance(args, dict):
            result, is_error = "Tool input must be a JSON object.", True
        elif problem := _check(tool, args):
            result, is_error = problem, True
        else:
            try:
                result, is_error = tool.fn(**args), False
            except ToolError as e:
                result, is_error = str(e), True
        self.log.append(Call(name, tool.trust.value if tool else "none", args if isinstance(args, dict) else {},
                             result, is_error))
        return result, is_error


_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool}


def _check(tool: Tool, args: dict) -> str:
    """A small schema check (strict tool use already guarantees this from the API; scripted tests don't)."""
    missing = [k for k in tool.required if k not in args]
    extra = [k for k in args if k not in tool.properties]
    if missing or extra:
        return f"Bad input for {tool.name}: missing {missing}, unexpected {extra}."
    for key, value in args.items():
        spec = tool.properties[key]
        expected = _TYPES.get(spec.get("type", "string"))
        if expected and not isinstance(value, expected):
            return f"Bad input for {tool.name}: {key} must be {spec.get('type')}."
        if "enum" in spec and value not in spec["enum"]:
            return f"Bad input for {tool.name}: {key} must be one of {json.dumps(spec['enum'])}."
    return ""
