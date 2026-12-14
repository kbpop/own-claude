import argparse
import os
import sys
from dataclasses import dataclass
from collections.abc import Callable

from openai import OpenAI

# CodeCrafters sets OPENROUTER_API_KEY and OPENROUTER_BASE_URL when it runs your tests.
# To run your program locally, set OPENROUTER_API_KEY to your own OpenRouter key.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

# CodeCrafters sets OPENROUTER_MODEL to anthropic/claude-haiku-4.5 when it runs your tests. Locally, you can set it to any model.
MODEL = os.getenv("OPENROUTER_MODEL", default="anthropic/claude-haiku-4.5")

# Tools TODO: Move the tool calls outside of this file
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

@dataclass(frozen=True)
class ToolCall:
    id: int
    type: str # not sure if this is relevant for this 
    func: Callable
    

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set. CodeCrafters sets it when you run `codecrafters test` or `codecrafters submit`. To run your program directly, set it to your own OpenRouter key.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": args.p}],
        tools=[READ_TOOL]
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    print("Logs from your program will appear here!", file=sys.stderr)

    if hasattr(chat.choices[0].message, 'tool_calls'):
      print(chat.choices[0].message.tool_calls)
      tool_calls_raw = chat.choices[0].message.tool_calls[0]

      # Create tool call
      tool_call = ToolCall(
          id=tool_calls_raw.id,
          func=tool_calls_raw.function,
          type=tool_calls_raw.type
          )

      # execute tool call
      print("my tool:")
      print(tool_call)
      tool_call.func()

    # print(chat.choices[0].message["tool_calls"])

if __name__ == "__main__":
    main()
