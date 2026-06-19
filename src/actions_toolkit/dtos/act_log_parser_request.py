from dataclasses import dataclass


@dataclass
class ActLogParserRequest:
    log_lines: list[str]
