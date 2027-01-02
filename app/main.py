"""Run Claude loop from here."""

import argparse
from argparse import Namespace

from openai import OpenAI

from app.config import AgentConfig, init_messages
from app.lsp_client import LSPClient
from helper.agent_loop import agent_loop
from helper.skills import Skills


def _check_args() -> Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("-p", "--prompt", required=True)
    return p.parse_args()


def main() -> None:
    """Run main claude loop."""
    args = _check_args()
    cfg = AgentConfig.from_env()
    messages = init_messages(args.prompt, Skills)
    lsp_client = LSPClient.from_environment()

    with OpenAI(
        api_key=cfg.api_key, base_url=cfg.base_url, max_retries=3, timeout=30.0
    ) as client:
        agent_loop(
            client=client,
            messages=messages,
            model=cfg.model,
            lsp_client=lsp_client,
        )


if __name__ == "__main__":
    main()
