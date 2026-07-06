import argparse
import re
import sys
from pathlib import Path

from actions_toolkit.dtos.summary_dtos import (
    ActLogParserRequest,
    ErrorScannerRequest,
    SummaryRendererRequest,
)
from actions_toolkit.services.act_log_parser import ActLogParser
from actions_toolkit.services.error_scanner import ErrorScanner
from actions_toolkit.services.summary_renderer import SummaryRenderer


class SummaryCli:
    @staticmethod
    def build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="actions-toolkit summary",
            description="Parse act workflow output and display a failure summary.",
        )
        parser.add_argument(
            "-d",
            "--detailed",
            action="store_true",
            help="Show detailed error context for each failed step",
        )
        parser.add_argument(
            "-o",
            "--output",
            metavar="FILE",
            type=Path,
            help="Write plain-text summary to FILE (no ANSI colors)",
        )
        parser.add_argument(
            "logfile",
            nargs="?",
            default="-",
            type=Path,
            help="Act log file (default: read from stdin)",
        )
        return parser

    @staticmethod
    def execute(args: list[str] | None = None) -> None:
        parser = SummaryCli.build_parser()
        parsed = parser.parse_args(args)

        if str(parsed.logfile) == "-":
            log_content = sys.stdin.read()
        else:
            log_path = Path(parsed.logfile)
            if not log_path.exists():
                print(f"Error: file not found: {parsed.logfile}", file=sys.stderr)
                sys.exit(2)
            log_content = log_path.read_text()

        log_lines = log_content.splitlines()

        parser_service = ActLogParser()
        parse_response = parser_service.execute(ActLogParserRequest(log_lines=log_lines))

        scanner = ErrorScanner()
        error_response = scanner.execute(ErrorScannerRequest(log_lines=log_lines))

        renderer = SummaryRenderer()
        render_response = renderer.execute(
            SummaryRendererRequest(
                jobs=parse_response.jobs,
                step_failures=parse_response.step_failures,
                errors=error_response.errors,
                detailed=parsed.detailed,
                color_enabled=True,
            )
        )

        output_text = render_response.output
        print(output_text)

        if parsed.output:
            plain = re.sub(r"\x1b\[[0-9;]*m", "", output_text)
            Path(parsed.output).write_text(plain)

        sys.exit(render_response.exit_code)


if __name__ == "__main__":
    SummaryCli.execute()
