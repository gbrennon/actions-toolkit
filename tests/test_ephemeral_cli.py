"""Integration tests for EphemeralCli using real git repos in /tmp/."""

import os
import subprocess
from pathlib import Path

from actions_toolkit.presentation.ephemeral_cli import EphemeralCli


def git_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(path), "config", "user.email", "test@test.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(path), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
    )
    (path / "README.md").write_text("# test")
    subprocess.run(
        ["git", "-C", str(path), "add", "-A"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(path), "commit", "-m", "init"],
        check=True,
        capture_output=True,
    )
    return path


def test_ephemeral_missing_source_repo(capsys) -> None:
    try:
        EphemeralCli.execute([])
    except SystemExit as e:
        assert e.code == 1

    captured = capsys.readouterr()
    assert "required" in captured.err or "required" in captured.out


def test_ephemeral_path_not_found(capsys) -> None:
    try:
        EphemeralCli.execute(["/tmp/nonexistent-repo-12345"])
    except SystemExit as e:
        assert e.code == 1

    captured = capsys.readouterr()
    assert "does not exist" in captured.err


def test_ephemeral_not_a_git_repo(tmp_path: Path, capsys) -> None:
    non_repo = tmp_path / "not-a-repo"
    non_repo.mkdir()

    try:
        EphemeralCli.execute([str(non_repo)])
    except SystemExit as e:
        assert e.code == 1

    captured = capsys.readouterr()
    assert "not a git repository" in captured.err


def test_ephemeral_default_container_engine_env() -> None:
    os.environ.pop("ACT_CONTAINER_ENGINE", None)
    assert EphemeralCli._default_container_engine() == "podman"

    os.environ["ACT_CONTAINER_ENGINE"] = "docker"
    assert EphemeralCli._default_container_engine() == "docker"
    del os.environ["ACT_CONTAINER_ENGINE"]


def test_ephemeral_preserve_default_env() -> None:
    os.environ.pop("CLEANUP_ON_EXIT", None)
    assert EphemeralCli._preserve_default() is False

    os.environ["CLEANUP_ON_EXIT"] = "false"
    assert EphemeralCli._preserve_default() is True
    del os.environ["CLEANUP_ON_EXIT"]


def test_ephemeral_container_socket() -> None:
    sock = EphemeralCli._container_socket("podman")
    assert sock.startswith("unix://")

    sock = EphemeralCli._container_socket("docker")
    assert sock.startswith("unix://")


def test_ephemeral_unknown_container_engine() -> None:
    try:
        EphemeralCli._container_socket("containerd")
    except ValueError as e:
        assert "containerd" in str(e)


def test_build_parser_defaults() -> None:
    parser = EphemeralCli.build_parser()
    ns = parser.parse_args(["/some/repo"])
    assert ns.source_repo == "/some/repo"
    assert ns.container == "podman"
    assert ns.no_cleanup is False
    assert ns.workflow is None
    assert ns.job is None
    assert ns.event is None
    assert ns.inputs == []
    assert ns.secrets == []


def test_build_parser_with_all_flags() -> None:
    parser = EphemeralCli.build_parser()
    ns = parser.parse_args([
        "-w", ".github/workflows/ci.yml",
        "-j", "test",
        "-e", "push",
        "-i", "env=staging",
        "-s", "TOKEN=abc",
        "/some/repo",
        "--",
        "--verbose",
    ])
    assert ns.source_repo == "/some/repo"
    assert ns.workflow == ".github/workflows/ci.yml"
    assert ns.job == "test"
    assert ns.event == "push"
    assert ns.inputs == ["env=staging"]
    assert ns.secrets == ["TOKEN=abc"]
    assert ns.act_args == ["--verbose"]


def test_ephemeral_invalid_container_engine_through_execute(capsys) -> None:
    try:
        EphemeralCli.execute(["-c", "containerd", "/tmp/some-path"])
    except SystemExit as e:
        assert e.code == 2

    captured = capsys.readouterr()
    assert "invalid choice" in captured.err


def test_ephemeral_full_execute_flow(tmp_path: Path, capsys) -> None:
    repo = git_repo(tmp_path / "source-repo")

    saved_path = os.environ.get("PATH", "")
    os.environ["PATH"] = "/tmp"

    try:
        EphemeralCli.execute([str(repo)])
    except FileNotFoundError:
        pass
    except OSError:
        pass
    finally:
        os.environ["PATH"] = saved_path

    captured = capsys.readouterr()
    assert "Working directory:" in captured.out
    assert "Running:" in captured.out
    parser = EphemeralCli.build_parser()
    ns = parser.parse_args([
        "-w", ".github/workflows/ci.yml",
        "-j", "test",
        "-e", "push",
        "-i", "env=staging",
        "-s", "TOKEN=abc",
        "/some/repo",
        "--",
        "--verbose",
    ])
    assert ns.source_repo == "/some/repo"
    assert ns.workflow == ".github/workflows/ci.yml"
    assert ns.job == "test"
    assert ns.event == "push"
    assert ns.inputs == ["env=staging"]
    assert ns.secrets == ["TOKEN=abc"]
    assert ns.act_args == ["--verbose"]
