from openai.types.chat import ChatCompletionMessageFunctionToolCall
from typing import Any

from helper.tools import READ_TOOL, ToolCall, exec_tool
import json


def agent_exec(chat: ChatCompletionMessageFunctionToolCall, messages: list[dict[str, Any]]) -> bool:

    for choice in chat.choices:
        messages.append(choice)

        if not choice.message.tool_calls:
            print(choice.message.content)
            return False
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

                    # execute tool call
                    exec_res = exec_tool(tool)
                    tool_res = tool.create_response(exec_res)
                    messages.append(tool_res)
                    return True
