"""The approval queue: anything that reaches a customer or commits the business waits here for a person.

A proposing tool never acts. It stores what it would do (`effect`) and a summary for the reviewer; only `approve`, which
the model has no tool for, runs the effect.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

Status = Literal["pending", "approved", "rejected"]


@dataclass
class Approval:
    id: str
    action: str
    summary: str
    details: dict[str, Any]
    effect: Callable[[], str] = field(repr=False)
    status: Status = "pending"
    outcome: str = ""


class ApprovalQueue:
    def __init__(self) -> None:
        self._items: dict[str, Approval] = {}
        self._ids = itertools.count(1)

    def propose(self, action: str, summary: str, details: dict[str, Any], effect: Callable[[], str]) -> Approval:
        approval = Approval(id=f"a{next(self._ids)}", action=action, summary=summary, details=details, effect=effect)
        self._items[approval.id] = approval
        return approval

    def pending(self) -> list[Approval]:
        return [a for a in self._items.values() if a.status == "pending"]

    def all(self) -> list[Approval]:
        return list(self._items.values())

    def approve(self, approval_id: str) -> Approval:
        """Run the proposed effect. Called by a person's action (a button, a CLI prompt), never by a tool."""
        approval = self._open(approval_id)
        approval.outcome = approval.effect()
        approval.status = "approved"
        return approval

    def reject(self, approval_id: str, reason: str = "") -> Approval:
        approval = self._open(approval_id)
        approval.status, approval.outcome = "rejected", reason
        return approval

    def _open(self, approval_id: str) -> Approval:
        approval = self._items.get(approval_id)
        if approval is None:
            raise KeyError(f"no approval {approval_id}")
        if approval.status != "pending":
            raise ValueError(f"approval {approval_id} is already {approval.status}")
        return approval
