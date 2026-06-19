from collections.abc import Sequence
from dataclasses import dataclass


@dataclass
class ActLogParserRequest:
    log_lines: Sequence[str]
