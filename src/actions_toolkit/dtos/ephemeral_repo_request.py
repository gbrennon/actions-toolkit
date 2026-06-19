from dataclasses import dataclass


@dataclass
class EphemeralRepoRequest:
    source_repo: str
    preserve: bool = False
