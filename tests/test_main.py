"""File to test the main function."""

from app.config import SYSTEM, USER, init_messages
from helper.skills import Skill, SkillRegistry
from tests.conftest import SKILL_BODY, SKILL_NAME, TEMP_SKILL_PATH
from helper.skill_registry import Skills

######################## Constants ########################

PROMPT = "This is some prompt."
SKILL_PROMPT = f"/{SKILL_NAME}"

SKILL_PROMPT_WITH_ARG = f"/{SKILL_NAME} hello bye_bye"
SKILL_PROMPT_WITH_ARG_OUTPUT = "Run : BYE hello bye_bye hello bye_bye"

SKILL_PROMPT_MULTI_ARG = f"/{SKILL_NAME} /{SKILL_NAME} hello bye_bye"
SKILL_PROMPT_MULTI_ARG_INVALID = f"/{SKILL_NAME} /Invalid hello bye_bye"
SKILL_PROMPT_WITH_ARG_OUTPUT_INVALID = (
    "Run : BYE /Invalid hello /Invalid hello bye_bye"
)


######################## Function Implementation ########################


def test_message_gen() -> None:
    """Test simple message generation."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    msg = init_messages(PROMPT, skills=skills)

    assert len(msg) == 1
    assert msg[0]["role"] == USER
    assert msg[0]["content"] == PROMPT


def test_message_gen_with_skill(temp_skill: None) -> None:
    """Test message generation with skill."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    msg = init_messages(PROMPT, skills=skills)

    assert len(msg) == 2
    assert msg[0]["role"] == SYSTEM
    assert msg[0]["content"] == skills.list_skills_message()

    assert msg[1]["role"] == USER
    assert msg[1]["content"] == PROMPT


def test_message_gen_with_skill_call(temp_skill: None) -> None:
    """Test message generation with skill invocation."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    msg = init_messages(SKILL_PROMPT, skills=skills)

    assert len(msg) == 2
    assert msg[0]["role"] == SYSTEM
    assert msg[0]["content"] == skills.list_skills_message()

    assert msg[1]["role"] == USER
    assert msg[1]["content"] == SKILL_BODY


def test_replace_body_args() -> None:
    """Test replace_body_args function."""
    output = Skill.replace_body_args(SKILL_BODY, ["hello", "bye_bye"])
    assert output == SKILL_PROMPT_WITH_ARG_OUTPUT


def test_message_gen_with_skill_call_args(temp_skill: None) -> None:
    """Test message generation with skill invocation."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    msg = init_messages(SKILL_PROMPT_WITH_ARG, skills=skills)

    assert len(msg) == 2
    assert msg[0]["role"] == SYSTEM
    assert msg[0]["content"] == skills.list_skills_message()

    assert msg[1]["role"] == USER
    assert msg[1]["content"] == SKILL_PROMPT_WITH_ARG_OUTPUT


def test_message_gen_multi_call_args(temp_skill: None) -> None:
    """Test message generation with skill invocation."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    msg = init_messages(SKILL_PROMPT_MULTI_ARG, skills=skills)

    assert len(msg) == 3
    assert msg[0]["role"] == SYSTEM
    assert msg[0]["content"] == skills.list_skills_message()

    assert msg[1]["role"] == USER
    assert msg[1]["content"] == SKILL_PROMPT_WITH_ARG_OUTPUT

    assert msg[2]["role"] == USER
    assert msg[2]["content"] == SKILL_PROMPT_WITH_ARG_OUTPUT
