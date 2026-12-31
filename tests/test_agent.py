"""Agent execution is tested."""

import logging
from itertools import batched
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

from openai.types.chat import (
    ChatCompletionMessage,
    ChatCompletionMessageFunctionToolCall,
)
from openai.types.chat.chat_completion import Choice
from openai.types.chat.chat_completion_message_function_tool_call import (
    Function,
)

from helper.tools import ToolRegistry

if TYPE_CHECKING:
    from collections.abc import Sequence

    import pytest


from openai.types.chat import (
    ChatCompletion,
)

from app.config import create_user_message
from helper.agent_loop import agent_exec, agent_loop
from helper.context import RunContext

######################## Test Constants ########################

CONTENT = "some result content"
TOOL_CALL_ID = "some tool id"
CONTEXT = RunContext(run_agent=lambda task: f"Executed task: {task}")

######################## Test Helper Functions ########################


def _chat_completion_base_response(content: str) -> ChatCompletion:

    msg: ChatCompletionMessage = ChatCompletionMessage(
        role="assistant", content=content
    )
    choice: Choice = Choice(finish_reason="stop", index=0, message=msg)
    return _create_chat_completion(choice)


def _chat_completion_tool_response() -> ChatCompletion:

    tools = ChatCompletionMessageFunctionToolCall(
        id=TOOL_CALL_ID,
        type="function",
        function=Function(
            name="Tool Call Name",
            arguments='{"toolAllArg1": "toolArgContent"}',
        ),
    )

    msg: ChatCompletionMessage = ChatCompletionMessage(
        role="assistant",
        content=CONTENT,
        tool_calls=[tools],
    )

    choice: Choice = Choice(finish_reason="stop", index=0, message=msg)
    return _create_chat_completion(choice)


def _create_chat_completion(
    choices: Choice | Sequence[Choice],
) -> ChatCompletion:
    """Create a ChatCompletion object from Choice or list[Choices]."""
    choice_list = [choices] if isinstance(choices, Choice) else list(choices)
    return ChatCompletion(
        id="some-id",
        choices=choice_list,
        created=0,
        model="some-model",
        object="chat.completion",
    )


######################## Test Agent Exec ########################


def test_agent_exec_base() -> None:
    """Function to test single base call."""
    data = _chat_completion_base_response(CONTENT)
    agent_parsing = agent_exec(data, CONTEXT)

    assert agent_parsing == CONTENT


@patch.object(ToolRegistry, "exec_tool", return_value=CONTENT)
def test_agent_exec_tool(mock_exec_tool: MagicMock) -> None:
    """Function to test single tool call."""
    data = _chat_completion_tool_response()
    agent_result = agent_exec(data, CONTEXT)

    assert isinstance(agent_result, list)
    assert agent_result[0]["role"] == "tool"
    assert agent_result[0]["tool_call_id"] == TOOL_CALL_ID
    assert agent_result[0]["content"] == CONTENT


######################## Test Agent Loop ########################


def test_agent_loop_base(caplog: pytest.LogCaptureFixture) -> None:
    """Function to agent loop."""
    caplog.set_level(logging.INFO)

    model = "someModel"
    messages = [create_user_message("somePrompt")]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = (
        _chat_completion_base_response(CONTENT)
    )

    agent_loop(client=mock_client, messages=messages, model=model)

    assert CONTENT in caplog.text


@patch.object(ToolRegistry, "exec_tool", return_value=CONTENT)
def test_agent_loop_tool(
    mock_agent_exec: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    """Function to test agent loop."""
    caplog.set_level(logging.INFO)

    model = "someModel"
    messages = [create_user_message("somePrompt")]

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _chat_completion_tool_response(),
        _chat_completion_tool_response(),
        _chat_completion_tool_response(),
        _chat_completion_base_response(CONTENT),
    ]

    agent_loop(client=mock_client, messages=messages, model=model)

    # messages:
    # [0]=user,
    # [1]=assistant,
    # [2]=tool,
    # [3]=assistant,
    # [4]=tool,
    # [5]=assistant,
    # [6]=tool

    assert len(messages) == 7

    assert CONTENT in caplog.text

    messages[1::2]

    for assistant_msg, tool_msg in batched(messages[1:], 2, strict=True):
        assert assistant_msg["role"] == "assistant"

        assert isinstance(assistant_msg["tool_calls"], list)
        assert assistant_msg["tool_calls"][0]["id"] == TOOL_CALL_ID

        assert tool_msg["role"] == "tool"
        assert tool_msg["tool_call_id"] == TOOL_CALL_ID
        assert tool_msg["content"] == CONTENT
