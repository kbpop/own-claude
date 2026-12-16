"""Tool call Implementation."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from openai.types.chat import ChatCompletionFunctionToolParam

######################## Tool Class ###########################

FUNCTION_TYPE: Literal["function"] = "function"
READ_TOOL_STR = "Read"
READ_TOOL_DESC = "Read and return the contents of a file"


@dataclass(frozen=True)
class ToolCall:
    """Container for all the Tools."""

    id: str
    name: str
    type: str  # not sure if this is relevant for this
    args: dict[str, Any]

    def exec_tool(self) -> None:
        """Execute the tool for current."""
        if self.name == READ_TOOL_STR:
            if "file_path" not in self.args:
                raise ValueError("Missing the file path for a read tool call")

            with open(self.args["file_path"]) as file:
                content = file.read()
                print(content)


######################## Custom Tool Calls ########################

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
