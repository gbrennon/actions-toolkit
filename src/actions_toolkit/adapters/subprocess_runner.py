import shutil
import subprocess


class SubprocessAdapter:
    def run(
        self,
        cmd: list[str],
        *,
        check: bool = True,
        capture_output: bool = False,
    ) -> None:
        subprocess.run(cmd, check=check, capture_output=capture_output)

    def which(self, name: str) -> str | None:
        return shutil.which(name)
