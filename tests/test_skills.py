"""Test Skills functionality."""

from helper.skills import (
    Skill,
    SkillRegistry,
)
from tests.conftest import (
    SKILL_BODY,
    SKILL_DESCRIPTION,
    SKILL_NAME,
    TEMP_SKILL_PATH,
)

######################## Test Skill functionality ########################


def test_skill_registry() -> None:
    """Test the SkillRegistry class init works."""
    registry = SkillRegistry.from_dir()
    assert isinstance(registry, SkillRegistry)
    assert registry._skills == {}


def test_skill_reading() -> None:
    """Test the SkillRegistry class init works."""
    registry = SkillRegistry()
    assert isinstance(registry, SkillRegistry)
    assert registry._skills == {}


def test_skill_read(temp_skill: None) -> None:
    """Function to test skill injection into agent."""
    registry = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    apple_skill = registry.read_skill(SKILL_NAME)

    assert apple_skill is not None
    assert apple_skill.name == SKILL_NAME
    assert apple_skill.description == SKILL_DESCRIPTION
    assert apple_skill.body == SKILL_BODY


def test_skill_registration(temp_skill: None) -> None:
    """Function to test skill injection into agent."""
    skills = SkillRegistry.from_dir(TEMP_SKILL_PATH)
    assert isinstance(skills.get_skill(SKILL_NAME), Skill)
