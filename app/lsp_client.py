"""Course-supplied LSP transport client. Document state belongs in your agent."""

import json
import os
import urllib.error
import urllib.request
from typing import Any, TYPE_CHECKING, Self

if TYPE_CHECKING:
    from collections.abc import Callable


class LSPClient:
    """LSP Client needed later."""
    url: str
    extension_to_language: dict[str, str]

    @classmethod
    def from_environment(cls) -> Self | None:
        """Create class from env."""
        if "CODECRAFTERS_LSP_URL" not in os.environ:
            return None
        return cls()

    def __init__(self) -> None:
        """Create LSP client."""
        self.url = os.environ["CODECRAFTERS_LSP_URL"]
        self.extension_to_language = self.call("configuration", {})["extensionToLanguage"]

    def call(self, action: str, payload: dict[str, Any]) -> Any:
        """Request LSP client."""
        request = urllib.request.Request(
            self.url + "/" + action,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(error.read().decode("utf-8")) from error

    def request(self, method: str, params: dict[str, Any]) -> Any:
        """Make request."""
        return self.call("request", {"method": method, "params": params})

    def notify(self, method: str, params: dict[str, Any]) -> Any:
        """Make notification."""
        return self.call("notify", {"method": method, "params": params})

    def notifications(self, after: int = 0, timeout_ms: int = 0) -> Any:
        """Make all notifications."""
        return self.call("notifications", {"after": after, "timeoutMs": timeout_ms})
