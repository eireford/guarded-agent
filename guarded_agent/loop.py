"""The agent loop: a plain Messages API tool loop with hard stops.

A manual loop rather than the SDK's tool runner, because a person must be able to sit between the model and anything
that leaves the building; here that happens inside the PROPOSE tools, and the loop's job is to stay small, logged and
bounded: at most `max_steps` model calls and `max_seconds` of wall-clock time per run.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .tools import Toolbox

MODEL = "claude-opus-5-5"
# If a safety classifier declines a turn, the API re-runs it on a fallback model it picks, inside the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass
class RunResult:
    briefing: str
    steps: int
    stopped_by: str  # "done", "max_steps", "max_seconds", "max_tokens", "refusal"
    usage: dict[str, int] = field(default_factory=dict)


def run(client: Any, *, system: str, task: str, toolbox: Toolbox, model: str = MODEL, effort: str = "medium",
        max_steps: int = 12, max_seconds: float = 180, max_tokens: int = 16000) -> RunResult:
    """Runs one task to its end or to a hard stop. `client` is `anthropic.Anthropic()` or a test double with the same
    `beta.messages.create`."""
    messages: list[dict] = [{"role": "user", "content": task}]
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0}
    started = time.monotonic()
    steps = 0
    response = None

    while True:
        if steps >= max_steps:
            return RunResult(_text(response), steps, "max_steps", usage)
        if time.monotonic() - started > max_seconds:
            return RunResult(_text(response), steps, "max_seconds", usage)
        steps += 1
        response = client.beta.messages.create(
            model=model,
            max_tokens=max_tokens,
            # The system prompt and tools never change within a run, so they are cached; the task comes after.
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            tools=toolbox.definitions(),
            messages=messages,
            output_config={"effort": effort},
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
        for key in usage:
            usage[key] += getattr(response.usage, key, 0) or 0

        if response.stop_reason == "refusal":
            return RunResult(_text(response), steps, "refusal", usage)
        if response.stop_reason == "max_tokens":
            return RunResult(_text(response), steps, "max_tokens", usage)
        if response.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": response.content})
            continue

        calls = [b for b in response.content if b.type == "tool_use"]
        if not calls:
            return RunResult(_text(response), steps, "done", usage)

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for call in calls:
            text, is_error = toolbox.call(call.name, call.input)
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": text, "is_error": is_error})
        # All results of one turn go back together, in one message.
        messages.append({"role": "user", "content": results})


def _text(response: Any) -> str:
    if response is None:
        return ""
    return "\n".join(b.text for b in response.content if b.type == "text").strip()
