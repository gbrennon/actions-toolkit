from dataclasses import dataclass


@dataclass
class ErrorScannerRequest:
    log_lines: list[str]
    error_patterns: list[str] | None = None
