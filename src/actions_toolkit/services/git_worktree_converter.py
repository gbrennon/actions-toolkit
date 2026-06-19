from pathlib import Path

from actions_toolkit.dtos.ephemeral_dtos import (
    GitWorktreeConverterRequest,
    GitWorktreeConverterResponse,
)
from actions_toolkit.ports.outbound import FileSystemPort, SubprocessPort


class GitWorktreeConverter:
    def __init__(self, fs: FileSystemPort, subprocess: SubprocessPort) -> None:
        self._fs = fs
        self._subprocess = subprocess

    def execute(
        self, request: GitWorktreeConverterRequest
    ) -> GitWorktreeConverterResponse:
        repo_path = request.repo_path
        git_path = f"{repo_path}/.git"

        if not self._fs.is_file(git_path):
            return GitWorktreeConverterResponse(converted=False, repo_path=repo_path)

        self._fs.unlink(git_path)

        self._subprocess.run(
            ["git", "-C", repo_path, "init"],
            check=True,
            capture_output=True,
        )
        self._subprocess.run(
            ["git", "-C", repo_path, "add", "-A"],
            check=True,
            capture_output=True,
        )
        self._subprocess.run(
            [
                "git",
                "-C",
                repo_path,
                "commit",
                "-m",
                "ephemeral: snapshot for act",
                "--allow-empty",
            ],
            check=True,
            capture_output=True,
        )

        return GitWorktreeConverterResponse(converted=True, repo_path=repo_path)
