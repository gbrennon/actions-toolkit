"""Unit tests for ActLogParser."""

from actions_toolkit.dtos.summary_dtos import ActLogParserRequest
from actions_toolkit.services.act_log_parser import ActLogParser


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
