"""guarded-agent: narrow tools at three trust levels, an approval queue, and fenced untrusted input for Claude agents."""

from .approvals import Approval, ApprovalQueue
from .loop import RunResult, run
from .tools import Toolbox, Trust
from .untrusted import fence

__all__ = ["Approval", "ApprovalQueue", "RunResult", "Toolbox", "Trust", "fence", "run"]
