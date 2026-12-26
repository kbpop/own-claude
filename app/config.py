"""File for containing the Agent information."""

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Self

from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from helper.skills import Skill, SkillRegistry

######################## Constants ########################

USER: Final = "user"
SYSTEM: Final = "system"
ARGUMENTS: Final = r"$ARGUMENTS"

######################## Helper Functions ########################


def create_user_message(content: str) -> ChatCompletionMessageParam:
    """Create the initial message list for the agent loop."""
    return ChatCompletionUserMessageParam(role=USER, content=content)


def create_system_message(content: str) -> ChatCompletionMessageParam:
    """Create the initial skill list for the agent loop."""
    return ChatCompletionSystemMessageParam(role=SYSTEM, content=content)


######################## Message Init ########################


def replace_body_args(body: str, args: list[str]) -> str:
    """Replace the args in body with the provided args."""
    arguments = " ".join(args)
    body = body.replace("$ARGUMENTS", arguments)
    for i, arg in enumerate(args):
        body = body.replace(f"${i}", arg)
    return body


def generate_skill(
    skills: SkillRegistry, skills_raw: list[str]
) -> Iterator[ChatCompletionMessageParam]:
    """Generate skill messages for the agent loop."""
    skill_list: list[Skill] = []
    arg_list = []
    is_skill_check = True

    for skill_invokes in skills_raw:
        skill = skills.get_skill(skill_invokes[1:])

        if (
            is_skill_check
            and skill_invokes.startswith("/")
            and skill is not None
        ):
            skill_list.append(skill)
        else:
            is_skill_check = False
            arg_list.append(skill_invokes)

    for skill in skill_list:
        if len(arg_list) > 0:
            yield create_user_message(
                replace_body_args(skill.replace_body(), arg_list)
            )
        else:  # no args
            yield create_user_message(skill.replace_body())


def init_messages(
    prompt: str, skills: SkillRegistry
) -> list[ChatCompletionMessageParam]:
    """Initialize messages for the agent loop."""
    if not skills:
        return [create_user_message(prompt)]

    if prompt.startswith("/"):
        split = prompt.split(" ")
        gen = generate_skill(skills, split)
        return [create_system_message(skills.list_skills_message()), *gen]

    return [
        create_system_message(skills.list_skills_message()),
        create_user_message(prompt),
    ]


######################## Agent Config ########################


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
