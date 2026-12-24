"""Run Claude loop from here."""

import argparse
from argparse import Namespace

from openai import OpenAI

from app.config import AgentConfig
from helper.agent_loop import agent_loop, create_message_list, create_skill_list
from helper.skills import SkillRegistry


def _check_args() -> Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("-p", "--prompt", required=True)
    return p.parse_args()


def main() -> None:
    """Run main claude loop."""
    args = _check_args()
    cfg = AgentConfig.from_env()
    Skills = SkillRegistry()

    messages = [create_message_list(args.prompt)]
    # skill invokation
    if messages[0]["content"].startswith("/"):
        split = messages[0]["content"].split("/")
        messages = [
            create_message_list(Skills.get_skill(skill).body)
            for skill in split[1:]
        ]

    if Skills.has_some_skill():
        messages.insert(0, create_skill_list(Skills.list_skills_message()))

    with OpenAI(
        api_key=cfg.api_key, base_url=cfg.base_url, max_retries=3, timeout=30.0
    ) as client:
        agent_loop(client=client, messages=messages, model=cfg.model)


if __name__ == "__main__":
    main()
