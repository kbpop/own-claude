from openai.types.chat import ChatCompletionMessageFunctionToolCall
from helper.tools import TOOL_LIST
from openai import OpenAI
from helper.tools import ToolCall, exec_tool
import json
from typing import TypeAlias

import logging

logger = logging.getLogger(__name__)

MessageList: TypeAlias = list[dict[str, str]]

def create_message_list(content: str) -> MessageList:
    return [{"role": "user", "content": content}]


def agent_exec(chat: ChatCompletionMessageFunctionToolCall) -> str | dict[str, str]:

    choice = chat.choices[0]  # TODO: Use the entire choice array

    if not choice.message.tool_calls:
        return choice.message.content
    else:  # some tool call
        for tool_calls_raw in choice.message.tool_calls:
            if isinstance(tool_calls_raw, ChatCompletionMessageFunctionToolCall):
                # Create tool call
                tool = ToolCall(
                    id=tool_calls_raw.id,
                    name=tool_calls_raw.function.name,
                    type=tool_calls_raw.type,
                    args=json.loads(tool_calls_raw.function.arguments),
                )
                exec_res = exec_tool(tool)
                tool_res = tool.create_response(exec_res)
                return tool_res


def agent_loop(client: OpenAI, messages: MessageList, model: str) -> None:

    chat = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOL_LIST,
    )

    if not chat.choices:
        raise RuntimeError("no choices in response")

    while True:
        res = agent_exec(chat)

        if type(res) == str:
            print(res)
            logging.info(res)
            break
        else:
            messages.append(res)
            logging.info(res)

        chat = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOL_LIST,
        )

        if not chat.choices:
            raise RuntimeError("no choices in response")
