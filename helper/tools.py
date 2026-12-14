
from dataclasses import dataclass
from collections.abc import Callable

######################## Tool Class ################################

@dataclass(frozen=True)
class ToolCall:
    id: int
    name: str
    type: str # not sure if this is relevant for this 
    args: any

    def exec_tool(self):
        print("This is my tool")
        print(self)

        if self.name is "Read":
          print("Would execute Read here")



######################## Advertise Tool ########################

READ_TOOL = {
  "type": "function",
  "function": {
    "name": "Read",
    "description": "Read and return the contents of a file",
    "parameters": {
      "type": "object",
      "properties": {
        "file_path": {
          "type": "string",
          "description": "The path to the file to read"
        }
      },
      "required": ["file_path"]
    }
  }
}


