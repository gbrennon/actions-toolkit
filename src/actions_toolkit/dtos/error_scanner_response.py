from dataclasses import dataclass, field


@dataclass
class ErrorScannerResponse:
    errors: list[str] = field(default_factory=list[str])
