from typing import Protocol


class OutputPort(Protocol):
    def print(self, text: str) -> None: ...
