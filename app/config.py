"""File for containing the Agent information."""

import os
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class AgentConfig:
    """Container for Agent configuration."""

    api_key: str
    base_url: str
    model: str

    @classmethod
    def from_env(cls) -> Self:
        """Read env for running Agent."""
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not set")

        return cls(
            api_key=api_key,
            base_url=os.getenv(
                "OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1"
            ),
            model=os.getenv(
                "OPENROUTER_MODEL", default="anthropic/claude-haiku-4.5"
            ),
        )
