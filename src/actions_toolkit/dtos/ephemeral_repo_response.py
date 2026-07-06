from dataclasses import dataclass


@dataclass
class EphemeralRepoResponse:
    temp_dir: str
