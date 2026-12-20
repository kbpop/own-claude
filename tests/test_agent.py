"""Agent execution is tested."""

import logging
from functools import singledispatch
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

if TYPE_CHECKING:
    import pytest
    from openai.types.chat.chat_completion import ChatCompletionMessage, Choice

from openai.types.chat import ChatCompletion, ChatCompletionMessageFunctionToolCall

from helper.agent_loop import agent_exec, agent_loop, create_message_list

######################## Test Constants ########################

CONTENT = "some result content"
TOOL_CALL_ID = "some tool id"

######################## Test Helper Functions ########################


def _chat_completion_base_response(content: str) -> ChatCompletion:

    msg: ChatCompletionMessage = {"role": "assistant", "content": content}
    choice: Choice = {"finish_reason": "stop", "index": 0, "message": msg}
    return _create_chat_completion(choice)


def _chat_completion_tool_response() -> ChatCompletion:

    tools = {
        "id": TOOL_CALL_ID,
        "type": "function",
        "function": {"name": "Tool Call Name", "arguments": '{"toolAllArg1": "toolArgContent"}'},
    }

    msg: ChatCompletionMessage = {"role": "assistant", "content": None, "tool_calls": [tools]}
    choice: Choice = {"finish_reason": "tool_calls", "index": 0, "message": msg}
    return _create_chat_completion(choice)


@singledispatch
def _create_chat_completion(choices: list[Choice]) -> ChatCompletion:
    """Create a ChatCompletion object with the given choices."""
    return ChatCompletion(
        id="some-id",
        choices=choices,
        created=0,
        model="some-model",
        object="chat.completion",
    )


@singledispatch
def _create_chat_completion(choice: Choice) -> ChatCompletion:
    """Create a ChatCompletion object with the given list choice."""
    return ChatCompletion(
        id="some-id",
        choices=[choice],
        created=0,
        model="some-model",
        object="chat.completion",
    )


######################## Test Agent Exec ########################


def test_agent_exec_base() -> None:
    """Function to test single bse call."""
    data: ChatCompletionMessageFunctionToolCall = _chat_completion_base_response(CONTENT)
    agent_parsing = agent_exec(data)

    assert agent_parsing == CONTENT


@patch("helper.agent_loop.exec_tool", return_value=CONTENT)
def test_agent_exec_tool(mock_exec_tool: MagicMock) -> None:
    """Function to test single tool call."""
    data: ChatCompletionMessageFunctionToolCall = _chat_completion_tool_response()
    agent_result = agent_exec(data)

    assert agent_result[0]["role"] == "tool"
    assert agent_result[0]["tool_call_id"] == TOOL_CALL_ID
    assert agent_result[0]["content"] == CONTENT


######################## Test Agent Loop ########################


def test_agent_loop_base(caplog: pytest.LogCaptureFixture) -> None:
    """Function to agent loop."""
    caplog.set_level(logging.INFO)

    model = "someModel"
    messages = create_message_list("somePrompt")

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = _chat_completion_base_response(CONTENT)

    agent_loop(client=mock_client, messages=messages, model=model, sleep_dur=0)

    assert CONTENT in caplog.text


@patch("helper.agent_loop.exec_tool", return_value=CONTENT)
def test_agent_loop_tool(mock_agent_exec: MagicMock, caplog: pytest.CaptureFixture) -> None:
    """Function to test agent loop."""
    caplog.set_level(logging.INFO)

    model = "someModel"
    messages = create_message_list("somePrompt")

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _chat_completion_tool_response(),
        _chat_completion_tool_response(),
        _chat_completion_tool_response(),
        _chat_completion_base_response(CONTENT),
    ]

    agent_loop(client=mock_client, messages=messages, model=model, sleep_dur=0)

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

    for i in range(1, len(messages), 2):
        assistant_idx = i
        tool_idx = i + 1

        assert messages[assistant_idx]["role"] == "assistant"
        assert messages[assistant_idx]["tool_calls"][0]["id"] == TOOL_CALL_ID

        assert messages[tool_idx]["role"] == "tool"
        assert messages[tool_idx]["tool_call_id"] == TOOL_CALL_ID
        assert messages[tool_idx]["content"] == CONTENT
