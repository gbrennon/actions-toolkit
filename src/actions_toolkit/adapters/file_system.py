import shutil
import tempfile
from pathlib import Path


class FileSystemAdapter:
    def exists(self, path: str) -> bool:
        return Path(path).exists()

    def is_file(self, path: str) -> bool:
        return Path(path).is_file()

    def is_dir(self, path: str) -> bool:
        return Path(path).is_dir()

    def unlink(self, path: str) -> None:
        Path(path).unlink()

    def make_temp_dir(self, prefix: str) -> str:
        return tempfile.mkdtemp(prefix=prefix)

    def remove_dir(self, path: str) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def copy_tree(self, src: str, dst: str) -> None:
        shutil.copytree(src, dst, symlinks=True)

    def copy_file(self, src: str, dst: str) -> None:
        shutil.copy2(src, dst, follow_symlinks=False)

    def list_dir(self, path: str) -> list[tuple[str, bool, bool]]:
        return [
            (item.name, item.is_dir(), item.is_symlink()) for item in Path(path).iterdir()
        ]
