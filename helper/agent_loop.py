"""File for executing agent loop."""

import json
import logging
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openai import OpenAI

from openai.types.chat import ChatCompletionMessageFunctionToolCall

from helper.tools import TOOL_LIST, ToolCall, exec_tool

logger = logging.getLogger(__name__)

type MessageList = list[dict[str, str]]


def create_message_list(content: str) -> MessageList:
    """Create t he initial message list for the agent loop."""
    return [{"role": "user", "content": content}]


def agent_exec(chat: ChatCompletionMessageFunctionToolCall) -> str | dict[str, str]:
    """Execute the agent loop for a single response."""
    choice = chat.choices[0]  # TODO: Use the entire choice array

    if not choice.message.tool_calls:
        return choice.message.content or ""

    tool_responses = []

    for tool_calls_raw in choice.message.tool_calls:
        if isinstance(tool_calls_raw, ChatCompletionMessageFunctionToolCall):
            tool = ToolCall(
                id=tool_calls_raw.id,
                name=tool_calls_raw.function.name,
                type=tool_calls_raw.type,
                args=json.loads(tool_calls_raw.function.arguments),
            )
            exec_res = exec_tool(tool)
            tool_responses.append(tool.create_response(exec_res))

    return tool_responses


def log_messages(messages: MessageList) -> None:
    """Iterate through the messages and log."""
    for msg in messages:
        logger.info(msg)


def agent_loop(*, client: OpenAI, messages: MessageList, model: str, sleep_dur: int = 0) -> None:
    """Run the agent loop until a final base response is received."""
    while True:
        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOL_LIST,
        )

        logger.info("response: %s\n", chat)

        if not chat.choices:
            raise RuntimeError("no choices in response")

        res = agent_exec(chat)

        if isinstance(res, str):
            print(res)
            logger.info(res)
            break
        else:
            messages.append(chat.choices[0].message.model_dump(exclude_none=True))
            messages.extend(res)
            logger.info(res)

        log_messages(messages)
        time.sleep(sleep_dur)
