"""Integration tests for StdoutAdapter using capsys."""

import pytest

from actions_toolkit.adapters.stdout import StdoutAdapter


def test_print(capsys: pytest.CaptureFixture[str]) -> None:
    adapter = StdoutAdapter()
    adapter.print("hello world")
    captured = capsys.readouterr()
    assert captured.out == "hello world\n"


def test_print_empty(capsys: pytest.CaptureFixture[str]) -> None:
    adapter = StdoutAdapter()
    adapter.print("")
    captured = capsys.readouterr()
    assert captured.out == "\n"


def test_print_multiple(capsys: pytest.CaptureFixture[str]) -> None:
    adapter = StdoutAdapter()
    adapter.print("first")
    adapter.print("second")
    captured = capsys.readouterr()
    assert captured.out == "first\nsecond\n"
