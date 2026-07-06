"""Unit tests for EphemeralRepoService using fake outbound ports."""

from actions_toolkit.dtos.ephemeral_dtos import (
    EphemeralRepoRequest,
    GitWorktreeConverterRequest,
    GitWorktreeConverterResponse,
)
from actions_toolkit.services.ephemeral_repo import EphemeralRepoService


class FakeFileSystem:
    """Fake FileSystemPort for EphemeralRepoService tests."""

    def __init__(self) -> None:
        self.temp_dirs: list[str] = []
        self.removed_dirs: list[str] = []
        self.copied_trees: list[tuple[str, str]] = []
        self.copied_files: list[tuple[str, str]] = []
        self._dirs: dict[str, list[tuple[str, bool, bool]]] = {}
        self._next_temp_counter = 0

    def exists(self, path: str) -> bool:
        return True

    def is_file(self, path: str) -> bool:
        return False

    def is_dir(self, path: str) -> bool:
        return True

    def unlink(self, path: str) -> None:
        pass

    def make_temp_dir(self, prefix: str) -> str:
        self._next_temp_counter += 1
        d = f"/tmp/{prefix}{self._next_temp_counter:06d}"
        self.temp_dirs.append(d)
        return d

    def remove_dir(self, path: str) -> None:
        self.removed_dirs.append(path)

    def copy_tree(self, src: str, dst: str) -> None:
        self.copied_trees.append((src, dst))

    def copy_file(self, src: str, dst: str) -> None:
        self.copied_files.append((src, dst))

    def list_dir(self, path: str) -> list[tuple[str, bool, bool]]:
        return self._dirs.get(path, [])

    def set_dir_contents(self, path: str, entries: list[tuple[str, bool, bool]]) -> None:
        self._dirs[path] = entries


class FakeSubprocess:
    """Fake SubprocessPort for EphemeralRepoService tests."""

    def __init__(self, rsync_available: bool = True) -> None:
        self.commands: list[list[str]] = []
        self._rsync_available = rsync_available

    def run(
        self,
        cmd: list[str],
        *,
        check: bool = True,
        capture_output: bool = False,
    ) -> None:
        self.commands.append(list(cmd))

    def which(self, name: str) -> str | None:
        return f"/usr/bin/{name}" if self._rsync_available else None


class FakeOutput:
    """Fake OutputPort for testing."""

    def __init__(self) -> None:
        self.messages: list[str] = []

    def print(self, text: str) -> None:
        self.messages.append(text)


class FakeWorktreeConverter:
    """Fake GitWorktreeConverterPort for testing."""

    def __init__(self) -> None:
        self.requests: list[GitWorktreeConverterRequest] = []

    def execute(
        self, request: GitWorktreeConverterRequest
    ) -> GitWorktreeConverterResponse:
        self.requests.append(request)
        return GitWorktreeConverterResponse(
            converted=True,
            repo_path=request.repo_path,
        )


def test_creates_temp_dir_and_copies_with_rsync() -> None:
    """Verify temp dir creation and rsync copy path."""
    fs = FakeFileSystem()
    sp = FakeSubprocess(rsync_available=True)
    out = FakeOutput()
    wt = FakeWorktreeConverter()

    svc = EphemeralRepoService(fs=fs, subprocess=sp, output=out, worktree_converter=wt)
    response = svc.execute(EphemeralRepoRequest(source_repo="/home/user/my-repo"))

    assert response.temp_dir.startswith("/tmp/act-run-my-repo-")
    assert len(fs.temp_dirs) == 1
    assert len(sp.commands) == 1
    assert sp.commands[0][0] == "rsync"
    assert len(wt.requests) == 1
    assert wt.requests[0].repo_path == response.temp_dir


def test_falls_back_to_cp_when_no_rsync() -> None:
    """Verify cp-based copy when rsync is unavailable."""
    fs = FakeFileSystem()
    fs.set_dir_contents(
        "/home/user/my-repo",
        [
            ("src", True, False),
            ("README.md", False, False),
            ("link", True, True),
        ],
    )
    sp = FakeSubprocess(rsync_available=False)
    out = FakeOutput()
    wt = FakeWorktreeConverter()

    svc = EphemeralRepoService(fs=fs, subprocess=sp, output=out, worktree_converter=wt)
    svc.execute(EphemeralRepoRequest(source_repo="/home/user/my-repo"))

    assert len(sp.commands) == 0
    td = fs.temp_dirs[0]
    assert ("/home/user/my-repo/src", f"{td}/src") in fs.copied_trees
    assert ("/home/user/my-repo/README.md", f"{td}/README.md") in fs.copied_files
    assert ("/home/user/my-repo/link", f"{td}/link") in fs.copied_files


def test_cleanup_removes_dir() -> None:
    """Verify cleanup removes the temp directory."""
    fs = FakeFileSystem()
    svc = EphemeralRepoService(
        fs=fs,
        subprocess=FakeSubprocess(),
        output=FakeOutput(),
        worktree_converter=FakeWorktreeConverter(),
    )
    svc.execute(EphemeralRepoRequest(source_repo="/home/user/my-repo"))
    temp_dir = fs.temp_dirs[0]
    svc.cleanup(preserve=False)
    assert temp_dir in fs.removed_dirs


def test_cleanup_preserves_and_logs() -> None:
    """Verify cleanup with preserve=True logs and does NOT remove."""
    fs = FakeFileSystem()
    out = FakeOutput()
    svc = EphemeralRepoService(
        fs=fs,
        subprocess=FakeSubprocess(),
        output=out,
        worktree_converter=FakeWorktreeConverter(),
    )
    svc.execute(EphemeralRepoRequest(source_repo="/home/user/my-repo"))
    temp_dir = fs.temp_dirs[0]
    svc.cleanup(preserve=True)
    assert temp_dir not in fs.removed_dirs
    assert len(out.messages) == 1
    assert "Preserved temp repository" in out.messages[0]


def test_cleanup_noop_when_not_executed() -> None:
    """Verify cleanup is a no-op when execute was never called."""
    fs = FakeFileSystem()
    out = FakeOutput()
    svc = EphemeralRepoService(
        fs=fs,
        subprocess=FakeSubprocess(),
        output=out,
        worktree_converter=FakeWorktreeConverter(),
    )
    svc.cleanup(preserve=False)
    assert len(fs.removed_dirs) == 0
    assert len(out.messages) == 0
