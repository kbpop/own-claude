"""Implementation of skills for the assistant."""

import logging
from dataclasses import dataclass
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

######################## Skill Consts ########################

SKILL_ACCESS_STR = "You have access to the following skills:\n"
SKILL_PATH = ".claude/skills"

######################## Skill Helper funcs ########################


def write_skill_file(skill_name: str, description: str, body: str) -> None:
    """Write a skill to the skills directory."""
    path = Path(SKILL_PATH) / skill_name
    path.mkdir(parents=True, exist_ok=True)

    skill_file = path / "SKILL.md"

    frontmatter = {
        "name": skill_name,
        "description": description,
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


@dataclass(slots=True)
class Skill:
    """Represents a skill for the assistant."""

    name: str
    description: str
    body: str

    def meta_str(self) -> dict[str, str]:
        """Return the metadata of the skill."""
        return f"- {self.name}: {self.description}"


@dataclass(slots=True)
class SkillRegistry:
    """Skill Container for the skills."""

    _skills: dict[str, Skill]

    def __init__(self) -> None:
        """Check if the skills directory exists and load the skills."""
        self._skills: dict[str, Skill] = {}

        files = Path(SKILL_PATH)
        if files.is_dir():
            skill_folders = [item for item in files.iterdir() if item.is_dir()]
            for skill_folder in skill_folders:
                skill_name = skill_folder.name
                self.register_skill(skill_name)

    def read_skill(self, skill_name: str) -> tuple[dict[str, str], str] | None:
        """Read a skill from the skills directory."""
        path = Path(SKILL_PATH) / skill_name / "SKILL.md"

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
            return [frontmatter, body]
        except (IndexError, AttributeError) as e:
            logger.info(
                f"{e}: Skill '{skill_name}' does not have a valid format."
            )
            return None

    def register_skill(self, skill_name: str) -> None:
        """Register a new skill and check if it exists."""
        if (raw_skill := self.read_skill(skill_name)) is None:
            return "Skill '{skill_name}' does not exist."

        skill = Skill(
            name=raw_skill[0]["name"],
            description=raw_skill[0]["description"],
            body=raw_skill[1],
        )

        self._skills[skill_name] = skill

    def get_skill(self, skill_name: str) -> Skill | None:
        """Get a registered skill by name."""
        return self._skills.get(skill_name)

    def list_skills_message(self) -> list[str]:
        """List all registered skills."""
        skills_msg = [SKILL_ACCESS_STR]
        skills_str = [skill.meta_str() for skill in self._skills.values()]
        skills_msg.extend(skills_str)

        return "\n".join(skills_msg)

    def has_some_skill(self) -> bool:
        """Check if any skill is registered."""
        return len(self._skills) > 0
