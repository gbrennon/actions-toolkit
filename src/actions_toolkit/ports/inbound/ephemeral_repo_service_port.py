from typing import Protocol

from actions_toolkit.dtos.ephemeral_dtos import (
    EphemeralRepoRequest,
    EphemeralRepoResponse,
)


class EphemeralRepoServicePort(Protocol):
    def execute(self, request: EphemeralRepoRequest) -> EphemeralRepoResponse: ...

    def cleanup(self, preserve: bool) -> None: ...
