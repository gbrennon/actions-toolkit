from typing import Protocol


class SubprocessPort(Protocol):
    def run(
        self,
        cmd: list[str],
        *,
        check: bool = True,
        capture_output: bool = False,
    ) -> None: ...

    def which(self, name: str) -> str | None: ...
