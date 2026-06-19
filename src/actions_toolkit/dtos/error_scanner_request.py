from collections.abc import Sequence
from dataclasses import dataclass


@dataclass
class ErrorScannerRequest:
    log_lines: Sequence[str]
    error_patterns: Sequence[str] | None = None
