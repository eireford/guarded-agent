"""A scripted stand-in for the Claude client, so the loop and the tools can be tested without a model or money.

Each scripted turn is a list of ("text", str) or ("tool", name, input) items. The client records every request.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any


def text(value: str) -> tuple:
    return ("text", value)


def tool(name: str, args: Any) -> tuple:
    return ("tool", name, args)


class ScriptedClient:
    def __init__(self, turns: list[list[tuple]], stop_reason: str | None = None) -> None:
        self.turns = list(turns)
        self.requests: list[dict] = []
        self.forced_stop = stop_reason
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **request: Any) -> SimpleNamespace:
        self.requests.append({**request, "messages": list(request.get("messages", []))})  # as sent, not as it grows
        turn = self.turns.pop(0) if self.turns else [text("(script ended)")]
        content = []
        for i, item in enumerate(turn):
            if item[0] == "text":
                content.append(SimpleNamespace(type="text", text=item[1]))
            else:
                content.append(SimpleNamespace(type="tool_use", id=f"tu{len(self.requests)}_{i}", name=item[1],
                                               input=item[2]))
        has_tools = any(b.type == "tool_use" for b in content)
        stop = self.forced_stop or ("tool_use" if has_tools else "end_turn")
        return SimpleNamespace(content=content, stop_reason=stop,
                               usage=SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=0))
