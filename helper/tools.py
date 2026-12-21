"""Tool call Implementation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Self

if TYPE_CHECKING:
    from collections.abc import Callable

    from openai.types.chat import (
        ChatCompletionFunctionToolParam,
        ChatCompletionMessageFunctionToolCall,
        ChatCompletionToolMessageParam,
    )
from pydantic import ConfigDict, TypeAdapter, ValidationError, validate_call

######################## Const ########################

FUNCTION_TYPE: Literal["function"] = "function"
_JSON_OBJECT = TypeAdapter(dict[str, Any])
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
    raw_args: str

    def create_response(self, content: str) -> ChatCompletionToolMessageParam:
        """Create Agent loop Response Object."""
        return {"role": "tool", "tool_call_id": self.id, "content": content}

    @classmethod
    def from_openai(cls, raw: ChatCompletionMessageFunctionToolCall) -> Self:
        """Create a ToolCall from LLM tool call request."""
        return cls(
            id=raw.id,
            name=raw.function.name,
            type=raw.type,
            raw_args=raw.function.arguments,
        )


@validate_call(config=ConfigDict(strict=True))
def read_file(*, file_path: str) -> str:
    """Plain Read File."""
    return Path(file_path).read_text(encoding="utf-8")


TOOLS: dict[str, Callable[..., str]] = {READ_TOOL_STR: read_file}


def exec_tool(tool: ToolCall) -> str:
    """Execute the tool for current."""
    if (func := TOOLS.get(tool.name)) is None:
        return f"Unknown Tool '{tool.name}'"
    try:
        kwargs = _JSON_OBJECT.validate_json(tool.raw_args)
        return func(**kwargs)
    except (ValidationError, TypeError) as err:
        return f"Error: invalid arguments for '{tool.name}': {err}"
    except (OSError, UnicodeDecodeError) as err:
        return f"Error: failed executing '{tool.name}': {err}"
