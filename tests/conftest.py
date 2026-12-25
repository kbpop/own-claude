"""File for test fixtures."""

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

import helper.skills as skills_mod

if TYPE_CHECKING:
    from collections.abc import Iterator

######################## TEST CONSTS ########################

TEMP_SKILL_PATH = Path("/tmp/skills")
SKILL_NAME = "apple"
SKILL_DESCRIPTION = "Deploys the apple service to production."
SKILL_BODY = (
    "Run : BYE $0 $1 $ARGUMENTS"
)

######################## Test Fixtures ########################

@pytest.fixture
def temp_skill(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fixture to create a temporary skill file for testing."""
    monkeypatch.setattr(skills_mod, "SKILL_PATH", TEMP_SKILL_PATH)
    skills_mod.write_skill_file(SKILL_NAME, SKILL_DESCRIPTION, SKILL_BODY)
    try:
        yield
    finally:
        skills_mod.delete_skill_file(SKILL_NAME)
