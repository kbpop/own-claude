"""Tool call Implementation."""

from __future__ import annotations

import inspect
import subprocess
from collections.abc import Callable  # noqa: TC003
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Self, cast

if TYPE_CHECKING:
    from openai.types.chat import (
        ChatCompletionFunctionToolParam,
        ChatCompletionMessageFunctionToolCall,
        ChatCompletionToolMessageParam,
    )
    from openai.types.shared_params import FunctionDefinition


from enum import StrEnum

from pydantic import ConfigDict, TypeAdapter, ValidationError, validate_call

from helper.context import RunContext  # noqa: TC001
from helper.skills import FORK, Skills

######################## Const ########################

FUNCTION_TYPE: Literal["function"] = "function"
_JSON_OBJECT = TypeAdapter(dict[str, Any])

READ_TOOL_STR = "Read"
READ_TOOL_DESC = "Read and return the contents of a file"

WRITE_TOOL_STR = "Write"
WRITE_TOOL_DESC = "Write content to a file"

BASH_TOOL_STR = "Bash"
BASH_TOOL_DESC = "Execute a shell command"

SKILL_TOOL_STR = "Skill"
SKILL_TOOL_DESC = "Load a skill's instructions into the conversation"

LSP_TOOL_STR = "LSP"
LSP_TOOL_DESC = "Find where a symbol at a given file position is defined. Input line and character are one-based UTF-16; returned ranges are zero-based. Add 1 to each returned coordinate before reusing it as input."  # noqa: E501


######################## Tool Registry Class ########################


class PARAM(StrEnum):
    """Parameters for the tool functions."""

    FILE_PATH = "file_path"
    FILEPATH = "filePath"
    CONTENT = "content"
    COMMAND = "command"
    NAME = "name"
    ARGS = "args"

    # LSP Parameters
    OPERATION = "operation"
    LINE = "line"
    CHARACTER = "character"


PROPERTIES = {
    PARAM.FILE_PATH: {
        "type": "string",
        "description": "The path of the file",
    },
    PARAM.FILEPATH: {
        "type": "string",
        "description": "Absolute path, or a path relative to the agent's current working directory.",  # noqa: E501
    },
    PARAM.CONTENT: {
        "type": "string",
        "description": "The content to write to the file",
    },
    PARAM.COMMAND: {"type": "string", "description": "The command to execute"},
    PARAM.NAME: {
        "type": "string",
        "description": "The name of the skill to use",
    },
    PARAM.ARGS: {
        "type": "string",
        "description": "Optional arguments for the skill",
    },
    PARAM.OPERATION: {"type": "string", "enum": ["goToDefinition"]},
    PARAM.LINE: {
        "type": "integer",
        "minimum": 1,
        "description": "1-based line number of the symbol.",
    },
    PARAM.CHARACTER: {
        "type": "integer",
        "minimum": 1,
        "description": "1-based character offset in UTF-16 code units (same as character count for ASCII).",  # noqa: E501
    },
}


######################## Helper Functions ########################


def create_tool_function(
    *,
    tool_name: str,
    tool_description: str,
    properties: list[PARAM],
    required: list[PARAM] | None = None,
) -> ChatCompletionFunctionToolParam:
    """Create a tool function for the agent loop."""
    if required is None:
        required = properties

    properties_dict = {ele: PROPERTIES[ele] for ele in properties}

    func = {
        "name": tool_name,
        "description": tool_description,
        "parameters": {
            "type": "object",
            "required": required,
            "properties": properties_dict,
        },
    }

    return {"type": FUNCTION_TYPE, "function": cast("FunctionDefinition", func)}

def tool_wants_ctx(func: Callable[..., str]) -> bool:
    """Check if tool func requires context."""
    params = list(inspect.signature(func).parameters.values())
    return any(p.annotation == "RunContext" for p in params)

def tool_wants_ctx(func: Callable[..., str]) -> bool:
    """Check if tool func requires context."""
    params = list(inspect.signature(func).parameters.values())
    return any(p.annotation == "RunContext" for p in params)


######################## Tool Registry Class ########################


@dataclass(frozen=True, slots=True)
class ToolRegistryEntry:
    """Entry for the ToolRegistry."""

    tool: ChatCompletionFunctionToolParam
    func: Callable[..., str]


class ToolRegistry:
    """Registry for all the tools."""

    def __init__(self) -> None:
        """Initialize the ToolRegistry."""
        self._tools: dict[str, ToolRegistryEntry] = {}

    def register_tool(
        self,
        required: list[PARAM] | None = None,
        *,
        tool_name: str,
        tool_description: str,
        properties: list[PARAM],
        func: Callable[..., str],
    ) -> None:
        """Register a new tool."""
        if required is None:
            required = properties

        if tool_name in self._tools:
            raise ValueError(f"Tool '{tool_name}' is already registered.")

        self._tools[tool_name] = ToolRegistryEntry(
            tool=create_tool_function(
                tool_name=tool_name,
                tool_description=tool_description,
                properties=properties,
                required=required,
            ),
            func=func,
        )

    def get_tool(
        self, tool_name: str
    ) -> ChatCompletionFunctionToolParam | None:
        """Get a registered tool by name."""
        return (
            entry.tool
            if (entry := self._tools.get(tool_name)) is not None
            else None
        )

    def get_tool_func(self, tool_name: str) -> Callable[..., str] | None:
        """Get a registered tool implementation by name."""
        return (
            entry.func
            if (entry := self._tools.get(tool_name)) is not None
            else None
        )

    def list_tools(self) -> list[ChatCompletionFunctionToolParam]:
        """List all registered tools."""
        return [entry.tool for entry in self._tools.values()]

    def exec_tool(self, tool: ToolCall, ctx: RunContext) -> str:
        """Execute tool for current."""
        if (func := self.get_tool_func(tool.name)) is None:
            return f"Unknown Tool '{tool.name}'"

        try:
            kwargs = _JSON_OBJECT.validate_json(tool.raw_args)
        except ValidationError as err:
            return (
                f"Error: Invalid json object arguments for '{tool.name}': {err}"
            )

        try:
            if tool_wants_ctx(func):
                return func(ctx=ctx, **kwargs)
            return func(**kwargs)
        except ValidationError as err:
            return f"Error: invalid arguments for '{tool.name}': {err}"
        except (OSError, UnicodeDecodeError) as err:
            return f"Error: failed executing '{tool.name}': {err}"


######################## Tool Function Implmentation ###########################


@validate_call(config=ConfigDict(strict=True))
def read_file(*, file_path: str) -> str:
    """Read File."""
    return Path(file_path).read_text(encoding="utf-8")


@validate_call(config=ConfigDict(strict=True))
def write_file(*, file_path: str, content: str) -> str:
    """Write File."""
    Path(file_path).write_text(content, encoding="utf-8")
    return content


@validate_call(config=ConfigDict(strict=True))
def execute_bash(*, command: str) -> str:
    """Execute bash command."""
    result = subprocess.run(
        ["bash", "-c", command], check=True, capture_output=True, text=True
    )
    if result.returncode == 0:
        return result.stdout
    return result.stderr


@validate_call(config=ConfigDict(strict=True))
def execute_skill(
    *, ctx: RunContext, name: str, args: list[str] | None = None
) -> str:
    """Execute skill function."""
    if (skill := Skills.get_skill(name)) is None:
        return f"Error: Skill '{name}' does not exist."

    replaced_body = skill.replace_body_args(skill.body, args)

    if skill.context == FORK:
        return ctx.run_agent(replaced_body)

    return replaced_body


@validate_call(config=ConfigDict(strict=True))
def execute_lsp(
    *,
    ctx: RunContext,
    operation: str,
    filePath: str,
    line: int,
    character: int,
) -> str:
    """Execute LSP operation."""
    return "LSP is not implemented yet"


######################## Tool Registration ###########################


def global_tool_registration() -> ToolRegistry:
    """Contains the tool registration config."""
    tools = ToolRegistry()

    tools.register_tool(
        tool_name=READ_TOOL_STR,
        tool_description=READ_TOOL_DESC,
        properties=[PARAM.FILE_PATH],
        func=read_file,
    )

    tools.register_tool(
        tool_name=WRITE_TOOL_STR,
        tool_description=WRITE_TOOL_DESC,
        properties=[PARAM.FILE_PATH, PARAM.CONTENT],
        func=write_file,
    )

    tools.register_tool(
        tool_name=BASH_TOOL_STR,
        tool_description=BASH_TOOL_DESC,
        properties=[PARAM.COMMAND],
        func=execute_bash,
    )

    tools.register_tool(
        tool_name=SKILL_TOOL_STR,
        tool_description=SKILL_TOOL_DESC,
        required=[PARAM.NAME],
        properties=[PARAM.NAME, PARAM.ARGS],
        func=execute_skill,
    )

    tools.register_tool(
        tool_name=LSP_TOOL_STR,
        tool_description=LSP_TOOL_DESC,
        properties=[
            PARAM.OPERATION,
            PARAM.FILEPATH,
            PARAM.LINE,
            PARAM.CHARACTER,
        ],
        func=execute_lsp,
    )
    return tools


######################## Tool External Response ###########################


@dataclass(frozen=True, slots=True)
class ToolCall:
    """Container for external calls from LLM."""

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
