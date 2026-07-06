from typing import Protocol

from actions_toolkit.dtos.ephemeral_dtos import (
    ActCommandBuilderRequest,
    ActCommandBuilderResponse,
)


class ActCommandBuilderPort(Protocol):
    def execute(self, request: ActCommandBuilderRequest) -> ActCommandBuilderResponse: ...
