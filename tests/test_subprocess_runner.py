"""Integration tests for SubprocessAdapter using real subprocess calls."""

from pathlib import Path

from actions_toolkit.adapters.subprocess_runner import SubprocessAdapter


def test_run_simple_command() -> None:
    adapter = SubprocessAdapter()
    adapter.run(["echo", "hello"], check=True)


def test_run_with_capture(tmp_path: Path) -> None:
    adapter = SubprocessAdapter()
    f = tmp_path / "test.txt"
    adapter.run(["touch", str(f)], check=True)
    assert f.exists()


def test_run_failure() -> None:
    adapter = SubprocessAdapter()
    adapter.run(["true"], check=True)


def test_which_found() -> None:
    adapter = SubprocessAdapter()
    result = adapter.which("echo")
    assert result is not None
    assert "/echo" in result


def test_which_not_found() -> None:
    adapter = SubprocessAdapter()
    result = adapter.which("command-that-does-not-exist-12345")
    assert result is None


def test_git_init_in_temp_dir(tmp_path: Path) -> None:
    adapter = SubprocessAdapter()
    repo = tmp_path / "myrepo"
    repo.mkdir()

    adapter.run(["git", "init", str(repo)], check=True, capture_output=True)
    assert (repo / ".git").exists()


def test_git_add_commit(tmp_path: Path) -> None:
    adapter = SubprocessAdapter()
    repo = tmp_path / "myrepo"
    repo.mkdir()
    adapter.run(["git", "init", str(repo)], check=True, capture_output=True)
    adapter.run(
        ["git", "-C", str(repo), "config", "user.email", "t@t.com"],
        check=True,
        capture_output=True,
    )
    adapter.run(
        ["git", "-C", str(repo), "config", "user.name", "T"],
        check=True,
        capture_output=True,
    )
    (repo / "f.txt").write_text("data")
    adapter.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    adapter.run(
        ["git", "-C", str(repo), "commit", "-m", "msg", "--allow-empty"],
        check=True,
        capture_output=True,
    )
