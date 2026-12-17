"""Run Claude loop from here."""

import argparse
import json
import os

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageFunctionToolCall

from helper.tools import READ_TOOL, ToolCall, exec_tool

# CodeCrafters sets OPENROUTER_API_KEY and OPENROUTER_BASE_URL when it runs your tests.
# To run your program locally, set OPENROUTER_API_KEY to your own OpenRouter key.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

# CodeCrafters sets OPENROUTER_MODEL
# to anthropic/claude-haiku-4.5 when it runs your tests.
# Locally, you can set it to any model.
MODEL = os.getenv("OPENROUTER_MODEL", default="anthropic/claude-haiku-4.5")


def main() -> None:
    """Run main claude loop."""
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set."
            " CodeCrafters sets it when you run `codecrafters test` or `codecrafters submit`."
            "To run your program directly, set it to your own OpenRouter key."
        )

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": args.p}],
        tools=[READ_TOOL],
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    choice = chat.choices[0]

    if choice.message.tool_calls:
        for tool_calls_raw in choice.message.tool_calls:
            if isinstance(tool_calls_raw, ChatCompletionMessageFunctionToolCall):
                # Create tool call
                tool = ToolCall(
                    id=tool_calls_raw.id,
                    name=tool_calls_raw.function.name,
                    type=tool_calls_raw.type,
                    args=json.loads(tool_calls_raw.function.arguments),
                )

                # execute tool call
                res = exec_tool(tool)
                print(res)
    else:
        print(choice.message.content)


if __name__ == "__main__":
    main()
