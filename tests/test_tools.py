"""Test tool call functionality."""

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from helper.tools import (
    BASH_TOOL_STR,
    PARAM,
    READ_TOOL_STR,
    WRITE_TOOL_STR,
    SKILL_TOOL_STR,
    ToolCall,
    ToolRegistry,
    execute_bash,
    read_file,
    write_file,
    execute_skill,
)

if TYPE_CHECKING:
    from pathlib import Path

from tests.conftest import (
    temp_skill,
    SKILL_NAME,
    SKILL_BODY,
    ARG0,
    ARG1,
    SKILL_BODY_ARGS,
)

######################## Consts ########################

CONTENT = "some content"

######################## Helper Test Functions ########################


def _create_temp_file(tmp_path: Path, content: str) -> Path:
    """Create a temporary file and return its path."""
    d = tmp_path / "temp"
    d.mkdir()
    p = d / "test.txt"
    p.write_text(content)
    return p


######################## Test Individual Tools ########################


def test_tool_read(tmp_path: Path) -> None:
    """Test reading a file using the read_file tool."""
    file_path = _create_temp_file(tmp_path, CONTENT)

    assert read_file(file_path=str(file_path)) == CONTENT


def test_tool_write(tmp_path: Path) -> None:
    """Test writing to a file using the write_file tool."""
    file_path = tmp_path / "test_write.txt"
    written_content = write_file(file_path=str(file_path), content=CONTENT)

    assert file_path.read_text() == CONTENT
    assert written_content == CONTENT


def test_tool_bash() -> None:
    """Test bash execution using the bash tool."""
    result = execute_bash(command=f"echo {CONTENT}")
    assert result == f"{CONTENT}\n"


def test_tool_skill(temp_skill: None) -> None:
    """Test bash execution using the bash tool."""
    result = execute_skill(name=SKILL_NAME)
    assert result == SKILL_BODY


def test_tool_skill_args(temp_skill: None) -> None:
    """Test bash execution using the bash tool."""
    result = execute_skill(name=SKILL_NAME, args=[ARG0, ARG1])
    assert result == SKILL_BODY_ARGS


######################## Test Routing Tools ########################


@pytest.mark.parametrize(
    "tool_name, param",
    [
        (READ_TOOL_STR, [PARAM.FILE_PATH]),
        (WRITE_TOOL_STR, [PARAM.FILE_PATH, PARAM.CONTENT]),
        (BASH_TOOL_STR, [PARAM.COMMAND]),
        (SKILL_TOOL_STR, [PARAM.NAME]),
    ],
)
def test_exec_tool(tool_name: str, param: list[PARAM]) -> None:
    """Test executing a tool from the ToolRegistry."""
    mock_func = MagicMock(return_value=CONTENT)

    tools = ToolRegistry()
    tools.register_tool(
        tool_name=tool_name,
        tool_description=f"Mock {tool_name} tool",
        properties=param,
        func=mock_func,
    )

    tool = ToolCall(
        id="test_id",
        name=tool_name,
        type="function",
        raw_args='{"file_path": "test.txt"}',
    )

    assert tools.exec_tool(tool) == CONTENT
    mock_func.assert_called_once_with(file_path="test.txt")
