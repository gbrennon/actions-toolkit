"""Integration tests for SummaryCli using real files and stdin."""

import subprocess
import sys
from pathlib import Path

import pytest

from actions_toolkit.presentation.summary_cli import SummaryCli

SAMPLE_LOG = """\
[Lint]   🐳  docker exec cmd=[node --version] user= workdir=
[Lint]   | v22.0.0
[Test] ⭐ Run Main Set up job
[Test]   ✅  Success - Main Set up job
[Test] ⭐ Run Main Run tests
[Test]   🐳  docker exec cmd=[bash --noprofile --norc -e -o pipefail /tmp/script.sh]
[Test]   | FAIL test_something (__main__.TestFeature)
[Test]   | Traceback (most recent call last):
[Test]   |   File "/tmp/test.py", line 42, in test_something
[Test]   |     self.assertEqual(1, 2)
[Test]   | AssertionError: 1 != 2
[Test]   ❌  Failure - Main Run tests [1.2s]
[Test]   | exitcode '1'
[Lint] ⭐ Run Main Run linter
[Lint]   ✅  Success - Main Run linter
[Test]   🏁  Job failed
[Lint]   🏁  Job succeeded
"""


def test_summary_from_file(tmp_path: Path) -> None:
    log_file = tmp_path / "act.log"
    log_file.write_text(SAMPLE_LOG)

    try:
        SummaryCli.execute([str(log_file)])
    except SystemExit as e:
        assert e.code == 1


def test_summary_from_stdin(capsys: pytest.CaptureFixture[str]) -> None:
    saved_stdin = sys.stdin
    sys.stdin = _StringIO(SAMPLE_LOG)

    try:
        SummaryCli.execute([])
    except SystemExit as e:
        assert e.code == 1
    finally:
        sys.stdin = saved_stdin

    captured = capsys.readouterr()
    assert "ACT WORKFLOW EXECUTION SUMMARY" in captured.out
    assert "FAILED" in captured.out
    assert "PASSED" in captured.out


def test_summary_file_not_found(capsys: pytest.CaptureFixture[str]) -> None:
    try:
        SummaryCli.execute(["/tmp/nonexistent-act-log.log"])
    except SystemExit as e:
        assert e.code == 2

    captured = capsys.readouterr()
    assert "Error: file not found" in captured.err


def test_summary_with_detailed(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    log_file = tmp_path / "act.log"
    log_file.write_text(SAMPLE_LOG)

    try:
        SummaryCli.execute(["-d", str(log_file)])
    except SystemExit as e:
        assert e.code == 1

    captured = capsys.readouterr()
    assert "AssertionError" in captured.out


def test_summary_with_output_file(tmp_path: Path) -> None:
    log_file = tmp_path / "act.log"
    log_file.write_text(SAMPLE_LOG)
    out_file = tmp_path / "report.txt"

    try:
        SummaryCli.execute(["-o", str(out_file), str(log_file)])
    except SystemExit as e:
        assert e.code == 1

    assert out_file.exists()
    content = out_file.read_text()
    assert "\x1b[" not in content
    assert "ACT WORKFLOW EXECUTION SUMMARY" in content


def test_summary_cli_main_block(tmp_path: Path) -> None:
    import subprocess
    log_file = tmp_path / "act.log"
    log_file.write_text(SAMPLE_LOG)
    result = subprocess.run(
        ["python", "-m", "actions_toolkit.presentation.summary_cli", str(log_file)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1 or result.returncode == 0
    assert "ACT WORKFLOW EXECUTION SUMMARY" in result.stdout


class _StringIO:
    def __init__(self, content: str) -> None:
        self._content = content
        self._pos = 0

    def read(self, size: int = -1) -> str:
        if size == -1:
            remaining = self._content[self._pos:]
            self._pos = len(self._content)
            return remaining
        result = self._content[self._pos : self._pos + size]
        self._pos += size
        return result

    def close(self) -> None:
        pass

    def __enter__(self) -> _StringIO:
        return self

    def __exit__(self, *args: object) -> None:
        pass
