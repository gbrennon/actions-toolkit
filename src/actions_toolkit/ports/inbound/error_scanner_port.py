from typing import Protocol

from actions_toolkit.dtos.summary_dtos import ErrorScannerRequest, ErrorScannerResponse


class ErrorScannerPort(Protocol):
    def execute(self, request: ErrorScannerRequest) -> ErrorScannerResponse: ...
