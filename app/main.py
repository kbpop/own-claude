"""Run Claude loop from here."""

import argparse
import os
from argparse import Namespace

from openai import OpenAI

from helper.agent_loop import agent_loop, create_message_list

# CodeCrafters sets OPENROUTER_API_KEY and OPENROUTER_BASE_URL when it runs your tests.
# To run your program locally, set OPENROUTER_API_KEY to your own OpenRouter key.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

# CodeCrafters sets OPENROUTER_MODEL
# to anthropic/claude-haiku-4.5 when it runs your tests.
# Locally, you can set it to any model.
MODEL = os.getenv("OPENROUTER_MODEL", default="anthropic/claude-haiku-4.5")


def _check_env() -> Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set."
            " CodeCrafters sets it when you run `codecrafters test` or `codecrafters submit`."
            "To run your program directly, set it to your own OpenRouter key."
        )
    return args


def main() -> None:
    """Run main claude loop."""
    args = _check_env()
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages = create_message_list(args.p)
    agent_loop(client=client, messages=messages, model=MODEL, sleep_dur=3)


if __name__ == "__main__":
    main()
