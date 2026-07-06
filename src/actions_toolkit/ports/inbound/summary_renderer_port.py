from typing import Protocol

from actions_toolkit.dtos.summary_dtos import (
    SummaryRendererRequest,
    SummaryRendererResponse,
)


class SummaryRendererPort(Protocol):
    def execute(self, request: SummaryRendererRequest) -> SummaryRendererResponse: ...
