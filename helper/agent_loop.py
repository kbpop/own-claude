"""File for executing agent loop."""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openai import OpenAI

from collections.abc import Callable, Sequence

from openai.types.chat import (
    ChatCompletion,
    ChatCompletionAssistantMessageParam,
    ChatCompletionMessage,
    ChatCompletionMessageFunctionToolCall,
    ChatCompletionMessageFunctionToolCallParam,
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
)

from helper.tools import TOOL_LIST, ToolCall, exec_tool

logger = logging.getLogger(__name__)

type CompleteFn = Callable[
    [Sequence[ChatCompletionMessageParam]], ChatCompletion
]


def create_message_list(content: str) -> list[ChatCompletionMessageParam]:
    """Create the initial message list for the agent loop."""
    return [{"role": "user", "content": content}]


def agent_exec(
    chat: ChatCompletion,
) -> str | list[ChatCompletionToolMessageParam]:
    """Execute the agent loop for a single response."""
    choice = chat.choices[0]  # TODO: handle multiple

    if choice.finish_reason == "length":
        raise RuntimeError("Model hit max_tokens limit (truncated response)")

    if not choice.message.tool_calls:
        return choice.message.content or ""

    calls = [
        ToolCall.from_openai(raw)
        for raw in choice.message.tool_calls
        if isinstance(raw, ChatCompletionMessageFunctionToolCall)
    ]

    return [call.create_response(exec_tool(call)) for call in calls]


def log_messages(messages: Sequence[ChatCompletionMessageParam]) -> None:
    """Iterate through the messages and log."""
    for msg in messages:
        logger.info(msg)


def to_assistant_param(
    msg: ChatCompletionMessage,
) -> ChatCompletionAssistantMessageParam:
    """Convert ChatCompletion to the appropriate Assistant msg."""
    param: ChatCompletionAssistantMessageParam = {
        "role": "assistant",
        "content": msg.content,
    }
    if msg.tool_calls:
        calls: list[ChatCompletionMessageFunctionToolCallParam] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in msg.tool_calls
            if isinstance(tc, ChatCompletionMessageFunctionToolCall)
        ]
        param["tool_calls"] = calls
    return param


def agent_loop(
    *, client: OpenAI, messages: list[ChatCompletionMessageParam], model: str
) -> None:
    """Run the agent loop until a final base response is received."""
    max_turns = 5
    turns = 0

    while turns < max_turns:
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
            messages.append(to_assistant_param(chat.choices[0].message))
            messages.extend(res)
            logger.info(res)

        log_messages(messages)

        if len(messages) > 3 and messages[-3] == messages[-1]:
            turns += 1
