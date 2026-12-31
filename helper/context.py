"""Give context for agent loop for subagent."""

from collections.abc import Callable  # noqa: TC003
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RunContext:
    """Context for agent loop for subagent."""

    run_agent: Callable[..., str]
