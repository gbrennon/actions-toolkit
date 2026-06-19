"""Unit tests for ErrorScanner."""

from actions_toolkit.dtos.summary_dtos import ErrorScannerRequest
from actions_toolkit.services.error_scanner import ErrorScanner


def test_scan_errors() -> None:
    """Verify error pattern scanning works."""
    log = """\
[CI] | Unable to clone repository
[CI] | Error: something went wrong
[CI] | Error: something went wrong
"""
    scanner = ErrorScanner()
    response = scanner.execute(ErrorScannerRequest(log_lines=log.splitlines()))

    # "Unable to clone repository" and "Error: something went wrong" (deduped)
    assert len(response.errors) == 2
    assert any("Unable to clone" in e for e in response.errors)
    assert any("Error:" in e for e in response.errors)


def test_no_errors() -> None:
    """Verify scanner returns empty when no patterns match."""
    scanner = ErrorScanner()
    response = scanner.execute(
        ErrorScannerRequest(log_lines=["Everything is fine!", "All tests passed."])
    )
    assert len(response.errors) == 0


def test_custom_patterns() -> None:
    """Verify custom error patterns work."""
    scanner = ErrorScanner()
    response = scanner.execute(
        ErrorScannerRequest(
            log_lines=["[CI] | custom problem here"],
            error_patterns=["custom problem"],
        )
    )
    assert len(response.errors) == 1
    assert "custom problem here" in response.errors[0]
