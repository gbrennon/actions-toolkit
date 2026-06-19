"""Unit tests for SummaryRenderer."""

from actions_toolkit.dtos.summary_dtos import (
    JobResult,
    StepFailure,
    SummaryRendererRequest,
)
from actions_toolkit.services.summary_renderer import SummaryRenderer


def test_render_all_passed() -> None:
    """Verify renderer output when all jobs pass."""
    renderer = SummaryRenderer()
    response = renderer.execute(
        SummaryRendererRequest(
            jobs=[JobResult(name="CI", status="PASSED")],
            step_failures=[],
            errors=[],
            detailed=False,
            color_enabled=False,
        )
    )
    assert response.exit_code == 0
    assert "✓ All workflows passed!" in response.output
    assert "✓ PASSED" in response.output


def test_render_with_failures() -> None:
    """Verify renderer output when jobs fail."""
    renderer = SummaryRenderer()
    response = renderer.execute(
        SummaryRendererRequest(
            jobs=[JobResult(name="CI", status="FAILED")],
            step_failures=[
                StepFailure(
                    job_name="CI",
                    step_name="Run tests",
                    description="something broke",
                    exit_code="1",
                )
            ],
            errors=["Error: failed to build"],
            detailed=False,
            color_enabled=False,
        )
    )
    assert response.exit_code == 1
    assert "✗ Workflow execution had failures" in response.output
    assert "Run tests" in response.output
    assert "something broke" in response.output
    assert "Error: failed to build" in response.output


def test_render_no_jobs() -> None:
    """Verify renderer handles empty job list."""
    renderer = SummaryRenderer()
    response = renderer.execute(
        SummaryRendererRequest(
            jobs=[],
            step_failures=[],
            errors=[],
            detailed=False,
            color_enabled=False,
        )
    )
    assert response.exit_code == 0
    assert "(no job outcomes found)" in response.output
    assert "(none)" in response.output  # for both step failures and error details


def test_render_unknown_status() -> None:
    """Verify UNKNOWN job status rendering."""
    renderer = SummaryRenderer()
    response = renderer.execute(
        SummaryRendererRequest(
            jobs=[JobResult(name="CI", status="UNKNOWN")],
            step_failures=[],
            errors=[],
            detailed=False,
            color_enabled=False,
        )
    )
    assert "? UNKNOWN" in response.output
    assert response.exit_code == 0


def test_render_with_colors() -> None:
    """Verify ANSI codes are present when colors are enabled."""
    renderer = SummaryRenderer()
    response = renderer.execute(
        SummaryRendererRequest(
            jobs=[JobResult(name="CI", status="PASSED")],
            step_failures=[],
            errors=[],
            detailed=False,
            color_enabled=True,
        )
    )
    assert "\033[" in response.output  # ANSI escape codes present
