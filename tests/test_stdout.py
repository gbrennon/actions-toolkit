"""Integration tests for StdoutAdapter using capsys."""

from actions_toolkit.adapters.stdout import StdoutAdapter


def test_print(capsys) -> None:
    adapter = StdoutAdapter()
    adapter.print("hello world")
    captured = capsys.readouterr()
    assert captured.out == "hello world\n"


def test_print_empty(capsys) -> None:
    adapter = StdoutAdapter()
    adapter.print("")
    captured = capsys.readouterr()
    assert captured.out == "\n"


def test_print_multiple(capsys) -> None:
    adapter = StdoutAdapter()
    adapter.print("first")
    adapter.print("second")
    captured = capsys.readouterr()
    assert captured.out == "first\nsecond\n"
