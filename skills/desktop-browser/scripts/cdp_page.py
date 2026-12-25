from __future__ import annotations

from typing import Any

from json_socket import WebSocket


class Page:

    def __init__(self, port: str, target: str, timeout: float = 30):
        self.timeout = timeout
        self.counter = 0
        self.ws = WebSocket(f"ws://127.0.0.1:{port}/devtools/page/{target}", timeout=timeout)

    def __call__(self, method: str, **params: Any) -> dict[str, Any]:
        self.counter += 1
        self.ws.send({"id": self.counter, "method": method, "params": params})
        while True:
            message = self.ws.recv(timeout=self.timeout)
            if message.get("id") == self.counter:
                if "error" in message:
                    raise RuntimeError(message["error"].get("message", message["error"]))
                return message["result"]

    def evaluate(self, js: str) -> Any:
        reply = self("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True)
        if failed := reply.get("exceptionDetails"):
            raise RuntimeError((failed.get("exception") or {}).get("description") or failed.get("text"))
        return reply["result"].get("value")

    def close(self) -> None:
        self.ws.close()
