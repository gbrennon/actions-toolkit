"""Integration tests for __main__.py."""

import sys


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


def test_main_module_dispatches_summary_help(capsys) -> None:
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


def test_main_module_unknown_subcommand(capsys) -> None:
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
