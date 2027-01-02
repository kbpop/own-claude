"""File for test fixtures."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

import helper.skills as skills_mod

if TYPE_CHECKING:
    from collections.abc import Iterator

from helper.tools import execute_skill

######################## TEST CONSTS ########################

TEMP_SKILL_PATH = Path("/tmp/skills")
SKILL_NAME = "apple"
SKILL_DESCRIPTION = "Deploys the apple service to production."
SKILL_BODY = "Run : BYE $0 $1 $ARGUMENTS"

ARG0 = "Hello"
ARG1 = "Bye"
ARGUMENTS = f"{ARG0} {ARG1}"

SKILL_BODY_ARGS = f"Run : BYE {ARG0} {ARG1} {ARGUMENTS}"

######################## Test Fixtures ########################

# TODO: Isolate the skill registry for testing so that
# it doesn't affect the global state of the application.


@pytest.fixture
def temp_skill(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fixture to create a temporary skill file for testing."""
    monkeypatch.setattr(skills_mod, "SKILL_PATH", TEMP_SKILL_PATH)
    skills_mod.write_skill_file(
        skill_name=SKILL_NAME, description=SKILL_DESCRIPTION, body=SKILL_BODY
    )

    fresh_registry = skills_mod.SkillRegistry.from_dir(TEMP_SKILL_PATH)
    monkeypatch.setattr(skills_mod, "Skills", fresh_registry)

    exec_mod = sys.modules[execute_skill.__module__]
    if hasattr(exec_mod, "Skills"):
        monkeypatch.setattr(exec_mod, "Skills", fresh_registry)

    try:
        yield
    finally:
        skills_mod.delete_skill_file(SKILL_NAME)


@pytest.fixture
def temp_skill_fork(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fixture to create a temporary skill file for testing."""
    monkeypatch.setattr(skills_mod, "SKILL_PATH", TEMP_SKILL_PATH)
    skills_mod.write_skill_file(
        skill_name=SKILL_NAME,
        description=SKILL_DESCRIPTION,
        body=SKILL_BODY,
        fork=True,
    )

    fresh_registry = skills_mod.SkillRegistry.from_dir(TEMP_SKILL_PATH)
    monkeypatch.setattr(skills_mod, "Skills", fresh_registry)

    exec_mod = sys.modules[execute_skill.__module__]
    if hasattr(exec_mod, "Skills"):
        monkeypatch.setattr(exec_mod, "Skills", fresh_registry)

    try:
        yield
    finally:
        skills_mod.delete_skill_file(SKILL_NAME)
