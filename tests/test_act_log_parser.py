"""Unit tests for ActLogParser."""

from actions_toolkit.dtos.summary_dtos import ActLogParserRequest
from actions_toolkit.services.act_log_parser import ActLogParser


def _make_buf_lines(count: int, job: str = "CI") -> list[str]:
    """Generate lines with increasing context to overflow the internal buffer."""
    return [f"[{job}]   | line {i}" for i in range(count)]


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


def test_parse_jobs() -> None:
    """Verify job status parsing from 🏁 lines."""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=SAMPLE_LOG.splitlines()))

    job_names = [j.name for j in response.jobs]
    assert job_names == ["Test", "Lint"], f"Unexpected job order: {job_names}"

    job_map = {j.name: j.status for j in response.jobs}
    assert job_map["Test"] == "FAILED"
    assert job_map["Lint"] == "PASSED"

    assert len(response.step_failures) == 1
    sf = response.step_failures[0]
    assert sf.job_name == "Test"
    assert sf.step_name == "Main Run tests"
    assert sf.exit_code == "1"
    assert "AssertionError: 1 != 2" == sf.description


def test_no_failures() -> None:
    """Verify parser handles all-pass output correctly."""
    log = """\
[CI] ⭐ Run Main Build
[CI]   ✅  Success - Main Build
[CI]   🏁  Job succeeded
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.jobs) == 1
    assert response.jobs[0].status == "PASSED"
    assert len(response.step_failures) == 0


def test_no_job_lines() -> None:
    """Verify parser handles empty/malformed input gracefully."""
    parser = ActLogParser()
    response = parser.execute(
        ActLogParserRequest(log_lines=["random log line", "another line"])
    )

    assert len(response.jobs) == 0
    assert len(response.step_failures) == 0


def test_multiple_failures() -> None:
    """Verify multiple step failures in different jobs."""
    log = """\
[A] ⭐ Run Main Step1
[A]   | Error: something broke
[A]   ❌  Failure - Main Step1 [0.5s]
[A]   | exitcode '1'
[A]   🏁  Job failed
[B] ⭐ Run Main Step2
[B]   | fatal: another error
[B]   ❌  Failure - Main Step2 [0.3s]
[B]   | exitcode '2'
[B]   🏁  Job failed
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 2
    assert response.step_failures[0].job_name == "A"
    assert response.step_failures[1].job_name == "B"
    assert response.step_failures[0].exit_code == "1"
    assert response.step_failures[1].exit_code == "2"


def test_buffer_overflow() -> None:
    """Verify context buffer overflow handling (>40 lines before failure)."""
    lines = _make_buf_lines(50, "CI")
    lines.extend(
        [
            "[CI]   ❌  Failure - Main Run [1.0s]",
            "[CI]   | exitcode '1'",
        ]
    )
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=lines))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].job_name == "CI"
    assert response.step_failures[0].exit_code == "1"


def test_pending_failure_reset_by_step_boundary() -> None:
    """Verify pending failure reset when a new step starts before exit code."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI] ⭐ Run Main Step2
[CI]   ✅  Success - Main Step2
[CI]   🏁  Job succeeded
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].step_name == "Main Step1"
    assert response.step_failures[0].exit_code == ""


def test_context_scan_no_job_prefix() -> None:
    """Verify context scan handles lines without [Job] prefix gracefully."""
    log = """\
[CI] ⭐ Run Main Step1
some line without job prefix
[CI]   | Error: something broke
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert "something broke" in response.step_failures[0].description


def test_context_scan_different_job() -> None:
    """Verify context scan stops at lines from a different job."""
    log = """\
[A] ⭐ Run Main Step1
[B]   | Error: from other job
[A]   | Error: something broke
[A]   ❌  Failure - Main Step1 [0.5s]
[A]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert "from other job" not in response.step_failures[0].description


def test_boilerplate_pipe_content_skipped() -> None:
    """Verify boilerplate pipe content is excluded from error context."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   | 🐳  docker exec cmd=[bash]
[CI]   | [command] git config
[CI]   | Interpreted something
[CI]   | Reading file
[CI]   | Loaded config
[CI]   | Interpreting events
[CI]   | Found 1 workflow
[CI]   | Processed 1 match
[CI]   | Exporting results
[CI]   | Exported data
[CI]   | CodeQL scanned files
[CI]   | Post-processing results
[CI]   | Adding fingerprints
[CI]   | Error: real failure message
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    desc = response.step_failures[0].description
    assert desc == "Error: real failure message"
    assert "🐳" not in desc
    assert "[command]" not in desc


def test_empty_pipe_content_skipped() -> None:
    """Verify empty or whitespace-only pipe lines are skipped."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   |
[CI]   |   
[CI]   | Error: real problem
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].description == "Error: real problem"


def test_error_annotation_in_context() -> None:
    """Verify ::error:: annotation lines are captured in error context."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   ::error:: something went wrong
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].description == "::error::  something went wrong"


def test_brief_description_no_error_keywords() -> None:
    """Verify fallback to last error line when no keywords match."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   | just a note
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | exitcode '1'
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].description == "just a note"


def test_brief_description_no_context_lines() -> None:
    """Verify empty description when no error context exists at all."""
    log = """\
[CI] ❌  Failure - Main Step1 [0.5s]
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].description == ""


def test_extract_exitcode_no_match() -> None:
    """Verify empty exit code when pattern doesn't match."""
    log = """\
[CI] ⭐ Run Main Step1
[CI]   ❌  Failure - Main Step1 [0.5s]
[CI]   | finished with some message
"""
    parser = ActLogParser()
    response = parser.execute(ActLogParserRequest(log_lines=log.splitlines()))

    assert len(response.step_failures) == 1
    assert response.step_failures[0].exit_code == ""
