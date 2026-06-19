from dataclasses import dataclass, field


@dataclass
class ActCommandBuilderRequest:
    container_socket: str
    workflow: str | None = None
    job: str | None = None
    event: str | None = None
    inputs: list[str] = field(default_factory=list[str])
    secrets: list[str] = field(default_factory=list[str])
    extra_args: list[str] = field(default_factory=list[str])
