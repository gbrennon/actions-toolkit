from pathlib import Path

from actions_toolkit.dtos.ephemeral_dtos import (
    EphemeralRepoRequest,
    EphemeralRepoResponse,
    GitWorktreeConverterRequest,
)
from actions_toolkit.ports.inbound import GitWorktreeConverterPort
from actions_toolkit.ports.outbound import FileSystemPort, OutputPort, SubprocessPort


class EphemeralRepoService:
    def __init__(
        self,
        fs: FileSystemPort,
        subprocess: SubprocessPort,
        output: OutputPort,
        worktree_converter: GitWorktreeConverterPort,
    ) -> None:
        self._fs = fs
        self._subprocess = subprocess
        self._output = output
        self._worktree_converter = worktree_converter
        self._temp_dir: str | None = None

    def execute(self, request: EphemeralRepoRequest) -> EphemeralRepoResponse:
        source_path = Path(request.source_repo).resolve()
        repo_name = source_path.name

        self._temp_dir = self._fs.make_temp_dir(
            prefix=f"act-run-{repo_name}-",
        )

        if self._subprocess.which("rsync"):
            self._subprocess.run(
                [
                    "rsync",
                    "-a",
                    "--delete",
                    f"{source_path}/",
                    f"{self._temp_dir}/",
                ],
                check=True,
            )
        else:
            for name, is_dir, is_symlink in self._fs.list_dir(str(source_path)):
                src = f"{source_path}/{name}"
                dst = f"{self._temp_dir}/{name}"
                if is_dir and not is_symlink:
                    self._fs.copy_tree(src, dst)
                else:
                    self._fs.copy_file(src, dst)

        wt_request = GitWorktreeConverterRequest(repo_path=self._temp_dir)
        self._worktree_converter.execute(wt_request)

        return EphemeralRepoResponse(temp_dir=self._temp_dir)

    def cleanup(self, preserve: bool) -> None:
        if self._temp_dir is None:
            return

        if preserve:
            self._output.print(f"Preserved temp repository: {self._temp_dir}")
            return

        self._fs.remove_dir(self._temp_dir)
