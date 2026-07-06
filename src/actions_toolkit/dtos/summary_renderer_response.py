from dataclasses import dataclass


@dataclass
class SummaryRendererResponse:
    output: str
    exit_code: int
