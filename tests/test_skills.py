"""Test Skills functionality."""

import pytest

from helper.skills import (
    Skill,
    SkillRegistry,
    delete_skill_file,
    write_skill_file,
)

from typing import Iterator

######################## TEST CONSTS ########################

SKILL_NAME = "apple"
SKILL_DESCRIPTION = "Deploys the apple service to production."
SKILL_BODY = (
    "Run this word: BYE deploy script and report the version that was deployed."
)

######################## Create temp functionality ########################


@pytest.fixture
def temp_skill() -> Iterator[None]:
    """Fixture to create a temporary skill file for testing."""
    write_skill_file(SKILL_NAME, SKILL_DESCRIPTION, SKILL_BODY)
    yield  # wait for test
    delete_skill_file(SKILL_NAME)


######################## Test Skill functionality ########################


def test_skill_registry() -> None:
    """Test the SkillRegistry class init works."""
    registry = SkillRegistry()
    assert isinstance(registry, SkillRegistry)
    assert registry._skills == {}


def test_skill_reading() -> None:
    """Test the SkillRegistry class init works."""
    registry = SkillRegistry()
    assert isinstance(registry, SkillRegistry)
    assert registry._skills == {}


def test_skill_read(temp_skill: None) -> None:
    """Function to test skill injection into agent."""
    registry = SkillRegistry()
    apple_skill = registry.read_skill(SKILL_NAME)

    assert apple_skill is not None
    assert apple_skill[0]["name"] == SKILL_NAME
    assert apple_skill[0]["description"] == SKILL_DESCRIPTION
    assert apple_skill[1] == SKILL_BODY


def test_skill_registration(temp_skill: None) -> None:
    """Function to test skill injection into agent."""
    skills = SkillRegistry()
    assert isinstance(skills.get_skill(SKILL_NAME), Skill)
