from typing import Protocol

from actions_toolkit.dtos.ephemeral_dtos import (
    GitWorktreeConverterRequest,
    GitWorktreeConverterResponse,
)


class GitWorktreeConverterPort(Protocol):
    def execute(
        self, request: GitWorktreeConverterRequest
    ) -> GitWorktreeConverterResponse: ...
