from dataclasses import dataclass


@dataclass
class ActCommandBuilderResponse:
    command: list[str]
