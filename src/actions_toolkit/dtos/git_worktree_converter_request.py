from dataclasses import dataclass


@dataclass
class GitWorktreeConverterRequest:
    repo_path: str
