from dataclasses import dataclass


@dataclass
class GitWorktreeConverterResponse:
    converted: bool
    repo_path: str
