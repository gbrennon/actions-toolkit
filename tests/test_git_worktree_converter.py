"""Unit tests for GitWorktreeConverter using fake outbound ports."""

from actions_toolkit.dtos.ephemeral_dtos import GitWorktreeConverterRequest
from actions_toolkit.services.git_worktree_converter import GitWorktreeConverter


class FakeFileSystem:
    """Fake FileSystemPort for testing."""

    def __init__(
        self,
        files: set[str] | None = None,
        dirs: set[str] | None = None,
    ) -> None:
        self._files: set[str] = files or set()
        self._dirs: set[str] = dirs or set()
        self._unlinked: list[str] = []

    def exists(self, path: str) -> bool:
        return path in self._files or path in self._dirs

    def is_file(self, path: str) -> bool:
        return path in self._files

    def is_dir(self, path: str) -> bool:
        return path in self._dirs

    def unlink(self, path: str) -> None:
        self._unlinked.append(path)
        self._files.discard(path)

    def make_temp_dir(self, prefix: str) -> str:
        d = f"/tmp/{prefix}xxxx"
        self._dirs.add(d)
        return d

    def remove_dir(self, path: str) -> None:
        self._dirs.discard(path)

    def copy_tree(self, src: str, dst: str) -> None:
        self._dirs.add(dst)

    def copy_file(self, src: str, dst: str) -> None:
        self._files.add(dst)

    def list_dir(self, path: str) -> list[tuple[str, bool, bool]]:
        return []


class FakeSubprocess:
    """Fake SubprocessPort for testing."""

    def __init__(self) -> None:
        self.commands: list[list[str]] = []

    def run(
        self,
        cmd: list[str],
        *,
        check: bool = True,
        capture_output: bool = False,
    ) -> None:
        self.commands.append(list(cmd))

    def which(self, name: str) -> str | None:
        return f"/usr/bin/{name}"


def test_worktree_conversion() -> None:
    """Verify that a .git file triggers git init/add/commit."""
    fs = FakeFileSystem(files={"/tmp/repo/.git"})
    sp = FakeSubprocess()
    converter = GitWorktreeConverter(fs=fs, subprocess=sp)

    response = converter.execute(GitWorktreeConverterRequest(repo_path="/tmp/repo"))

    assert response.converted is True
    assert response.repo_path == "/tmp/repo"

    # .git file should have been unlinked
    assert "/tmp/repo/.git" in fs._unlinked

    # Three git commands should have been run
    assert len(sp.commands) == 3
    assert sp.commands[0] == ["git", "-C", "/tmp/repo", "init"]
    assert sp.commands[1] == ["git", "-C", "/tmp/repo", "add", "-A"]
    assert sp.commands[2] == [
        "git",
        "-C",
        "/tmp/repo",
        "commit",
        "-m",
        "ephemeral: snapshot for act",
        "--allow-empty",
    ]


def test_no_conversion_when_git_is_dir() -> None:
    """Verify no conversion when .git is a directory (not a worktree)."""
    fs = FakeFileSystem(dirs={"/tmp/repo/.git"})  # .git is a dir, not a file
    sp = FakeSubprocess()
    converter = GitWorktreeConverter(fs=fs, subprocess=sp)

    response = converter.execute(GitWorktreeConverterRequest(repo_path="/tmp/repo"))

    assert response.converted is False
    assert response.repo_path == "/tmp/repo"
    assert len(fs._unlinked) == 0
    assert len(sp.commands) == 0


def test_no_conversion_when_git_missing() -> None:
    """Verify no conversion when .git doesn't exist."""
    fs = FakeFileSystem()  # nothing exists
    sp = FakeSubprocess()
    converter = GitWorktreeConverter(fs=fs, subprocess=sp)

    response = converter.execute(GitWorktreeConverterRequest(repo_path="/tmp/repo"))

    assert response.converted is False
    assert len(sp.commands) == 0
