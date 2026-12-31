"""Give context for agent loop for subagent."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING


@dataclass(frozen=True, slots=True)
class RunContext:
    """Context for agent loop for subagent."""

    run_agent: Callable[..., str]
