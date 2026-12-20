"""Tool call Implementation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

    from openai.types.chat import ChatCompletionFunctionToolParam


######################## Const ########################

FUNCTION_TYPE: Literal["function"] = "function"
READ_TOOL_STR = "Read"
READ_TOOL_DESC = "Read and return the contents of a file"

######################## Custom Tool Calls Request ########################

# Could create a generator for this
READ_TOOL: ChatCompletionFunctionToolParam = {
    "type": FUNCTION_TYPE,
    "function": {
        "name": READ_TOOL_STR,
        "description": READ_TOOL_DESC,
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path to the file to read",
                }
            },
            "required": ["file_path"],
        },
    },
}


TOOL_LIST = [READ_TOOL]

######################## Tool Class Response ###########################


@dataclass(frozen=True, slots=True)
class ToolCall:
    """Container for all the Tools."""

    id: str
    name: str
    type: str
    args: dict[str, Any]

    def create_response(self, content: str) -> dict[str, str]:
        """Create Agent loop Response Object."""
        return {"role": "tool", "tool_call_id": self.id, "content": content}


def read_file(file_path: str) -> str:
    """Plain Read File."""
    return Path(file_path).read_text(encoding="utf-8")


TOOLS: dict[str, Callable[..., str]] = {READ_TOOL_STR: read_file}


def exec_tool(call: ToolCall) -> str:
    """Execute the tool for current."""
    if (func := TOOLS.get(call.name)) is None:
        raise ValueError(f"Unknown Tool {call.name}")
    return func(**call.args)
