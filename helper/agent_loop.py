"""File for executing agent loop."""

import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from openai import OpenAI

    from app.lsp_client import LSPClient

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

from app.config import create_user_message
from helper.context import RunContext
from helper.tools import ToolCall, global_tool_registration

logger = logging.getLogger(__name__)
tools = global_tool_registration()  # init tools

######################## Custom Typing ########################

type CompleteFn = Callable[
    [Sequence[ChatCompletionMessageParam]], ChatCompletion
]

######################## Helper functions ########################


def log_messages(messages: Sequence[ChatCompletionMessageParam]) -> None:
    """Iterate through the messages and log."""
    for msg in messages:
        logger.info(msg)


def pretty_print_messages(messages: list[ChatCompletionMessageParam]) -> None:
    """Pretty print the messages for debugging purposes."""
    for index, msg in enumerate(messages):
        pretty_msg = json.dumps(msg, indent=4)
        print(f"{index}: {pretty_msg}\n")


######################## Custom Typing ########################


def to_assistant_param(
    msg: ChatCompletionMessage,
) -> ChatCompletionAssistantMessageParam:
    """Convert ChatCompletion to the ChatCompletionAssistant."""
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


def agent_exec(
    chat: ChatCompletion, ctx: RunContext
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

    return [call.create_response(tools.exec_tool(call, ctx)) for call in calls]


def agent_loop(
    *,
    client: OpenAI,
    messages: list[ChatCompletionMessageParam],
    model: str,
    lsp_client: LSPClient | None = None,
) -> None:
    """Run the agent loop until a final base response is received."""
    max_turns = 5
    turns = 0

    def start_subagent(task: str) -> str:
        messages_sub_agent = [create_user_message(task)]
        agent_loop(
            client=client,
            model=model,
            messages=messages_sub_agent,
            lsp_client=lsp_client,
        )
        content = messages_sub_agent[-1].get("content")
        return content if isinstance(content, str) else ""

    context = RunContext(run_agent=start_subagent)

    while turns < max_turns:
        # pretty_print_messages(messages)

        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools.list_tools(),
        )

        logger.info("response: %s\n", chat)

        if not chat.choices:
            raise RuntimeError("no choices in response")

        res = agent_exec(chat, context)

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
        else:
            turns = 0
