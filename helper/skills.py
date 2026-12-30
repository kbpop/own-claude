"""Implementation of skills for the assistant."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

import yaml

logger = logging.getLogger(__name__)

######################## Skill Consts ########################

SKILL_ACCESS_STR = "You have access to the following skills:\n"
SKILL_PATH = Path(".claude/skills")
FORK = "fork"

######################## Skill Helper funcs ########################


def write_skill_file(
    *, skill_name: str, description: str, body: str, fork: bool = False
) -> None:
    """Write a skill to the skills directory."""
    path = Path(SKILL_PATH) / skill_name
    path.mkdir(parents=True, exist_ok=True)

    skill_file = path / "SKILL.md"

    frontmatter = {
        "name": skill_name,
        "description": description,
    }

    if fork:
        frontmatter = {
            "name": skill_name,
            "description": description,
            "context": FORK,
        }

    with open(skill_file, "w", encoding="utf-8") as f:
        f.write("---\n")
        yaml.dump(frontmatter, f)
        f.write("---\n\n")
        f.write(body)


def delete_skill_file(skill_name: str) -> None:
    """Delete a skill from the skills directory."""
    path = Path(SKILL_PATH) / skill_name / "SKILL.md"
    if path.exists():
        path.unlink()
    # Remove the skill directory if empty
    skill_dir = Path(SKILL_PATH) / skill_name
    if skill_dir.exists() and not any(skill_dir.iterdir()):
        skill_dir.rmdir()


######################## Skill functionality ########################


@dataclass(slots=True, frozen=True)
class Skill:
    """Represents a skill for the assistant."""

    name: str
    description: str
    body: str
    context: str | None
    dir: str

    def meta_str(self) -> str:
        """Return the metadata of the skill."""
        return f"- {self.name}: {self.description}"

    def has_bundled_files(self) -> bool:
        """Check if the skill has bundled files."""
        skill_dir = Path(self.dir)
        return any(p.name != "SKILL.md" for p in skill_dir.iterdir())

    @staticmethod
    def replace_body_args(body: str, args: list[str] | None = None) -> str:
        """Replace the args in body with the provided args."""
        if args is None or len(args) == 0:
            return body

        arguments = " ".join(args)
        body = body.replace("$ARGUMENTS", arguments)
        for i, arg in enumerate(args):
            body = body.replace(f"${i}", arg)
        return body

    def replace_body(self, args: list[str] | None = None) -> str:
        """Provide the content from skill."""
        if self.has_bundled_files():
            return (
                f"Skill: {self.name} (located at {self.dir})\n"
                f"Paths in the instructions below"
                f"are relative to that folder.\n\n"
                f"{self.replace_body_args(self.body, args)}"
            )
        return self.replace_body_args(self.body, args)


@dataclass(slots=True)
class SkillRegistry:
    """Skill Container for the skills."""

    path: Path = SKILL_PATH
    _skills: dict[str, Skill] = field(default_factory=dict)

    @classmethod
    def from_dir(cls, path: Path | str = SKILL_PATH) -> Self:
        """Create a SkillRegistry populated from a skills directory."""
        registry = cls(path=Path(path))
        if registry.path.is_dir():
            for skill_folder in registry.path.iterdir():
                if skill_folder.is_dir():
                    registry.register_skill(skill_folder.name)
        return registry

    def __bool__(self) -> bool:
        """Check at least one skill is registered."""
        return len(self._skills) > 0

    def read_skill(self, skill_name: str) -> Skill | None:
        """Read a skill from the skills directory."""
        path = self.path / skill_name / "SKILL.md"

        try:
            content = Path(path).read_text(encoding="utf-8")
            parts = content.split("---", 2)
        except FileNotFoundError:
            logger.info(f"Skill '{skill_name}' does not exist.")
            return None

        try:
            docs = list(yaml.safe_load_all(parts[1]))
            frontmatter = docs[0]
            body = parts[2].strip()

            return Skill(
                name=frontmatter["name"],
                description=frontmatter["description"],
                context=frontmatter.get("context"),
                body=body,
                dir=str(self.path / skill_name),
            )
        except (IndexError, AttributeError) as e:
            logger.info(
                f"{e}: Skill '{skill_name}' does not have a valid format."
            )
            return None

    def register_skill(self, skill_name: str) -> None:
        """Register a new skill and check if it exists."""
        if (skill := self.read_skill(skill_name)) is None:
            logger.info(f"Skill '{skill_name}' does not exist.")
            return

        self[skill_name] = skill

    def __setitem__(self, skill_name: str, skill: Skill) -> None:
        """Set a registered skill by name."""
        self._skills[skill_name] = skill

    def get_skill(self, skill_name: str) -> Skill | None:
        """Get a registered skill by name."""
        try:
            return self._skills.get(skill_name)
        except KeyError:
            logger.info(f"Skill '{skill_name}' is not registered.")
            return None

    def __getitem__(self, skill_name: str) -> Skill:
        """Get a registered skill by name."""
        return self._skills[skill_name]

    def list_skills_message(self) -> str:
        """List all registered skills."""
        skills_msg = [SKILL_ACCESS_STR]
        skills_str = [skill.meta_str() for skill in self._skills.values()]
        skills_msg.extend(skills_str)

        return "\n".join(skills_msg)

