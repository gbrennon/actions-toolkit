"""Integration tests for __main__.py."""

import subprocess
import sys
from pathlib import Path

import pytest


def test_main_module_runs_cli() -> None:
    """Verify python -m actions_toolkit -h shows usage."""
    from actions_toolkit import main

    saved = sys.argv[:]
    sys.argv = ["actions-toolkit", "--help"]
    try:
        main()
    except SystemExit:
        pass
    finally:
        sys.argv[:] = saved


def test_main_module_dispatches_summary_help(capsys: pytest.CaptureFixture[str]) -> None:
    """Verify running with --help shows usage."""
    from actions_toolkit import main

    saved = sys.argv[:]
    sys.argv = ["actions-toolkit", "--help"]
    try:
        main()
    except SystemExit:
        pass
    finally:
        sys.argv[:] = saved

    captured = capsys.readouterr()
    assert "Usage:" in captured.err or "Usage:" in captured.out


def test_main_module_unknown_subcommand(capsys: pytest.CaptureFixture[str]) -> None:
    """Verify unknown subcommand shows error."""
    from actions_toolkit import main

    saved = sys.argv[:]
    sys.argv = ["actions-toolkit", "nonexistent"]
    try:
        main()
    except SystemExit:
        pass
    finally:
        sys.argv[:] = saved

    captured = capsys.readouterr()
    assert "Unknown subcommand" in captured.err


def test_main_module_as_entry_point(tmp_path: Path) -> None:
    """Verify python -m actions_toolkit --help works via subprocess."""
    result = subprocess.run(
        [sys.executable, "-m", "actions_toolkit", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Usage:" in result.stdout or "Usage:" in result.stderr
