import re
from collections.abc import Sequence

from actions_toolkit.dtos.summary_dtos import (
    ActLogParserRequest,
    ActLogParserResponse,
    JobResult,
    StepFailure,
)


class ActLogParser:
    _JOB_LINE_PATTERN = re.compile(r"\[([^\]]+)\].*\U0001f3c1.*Job")
    _FAILURE_LINE_PATTERN = re.compile(r"\u274c.*Failure")
    _JOB_PREFIX_PATTERN = re.compile(r"\[([^\]]+)\]")
    _EXITCODE_PATTERN = re.compile(r"exitcode")
    _PIPE_LINE_PATTERN = re.compile(r"\|")
    _STEP_SUCCESS_PATTERN = re.compile(r"\u2705.*Success")
    _STEP_RUN_PATTERN = re.compile(r"\u2b50.*Run")
    _ERROR_ANNOTATION_PATTERN = re.compile(r"::error::")

    _BOILERPLATE_PATTERNS: list[re.Pattern[str]] = [
        re.compile(r"^\U0001f433[ \t]*docker"),
        re.compile(r"^\[command\]"),
        re.compile(r"^Interpreted"),
        re.compile(r"^Reading"),
        re.compile(r"^Loaded"),
        re.compile(r"^Interpreting"),
        re.compile(r"^Finished"),
        re.compile(r"^Found"),
        re.compile(r"^Processed"),
        re.compile(r"^Exporting"),
        re.compile(r"^Exported"),
        re.compile(r"^CodeQL[ \t]scanned"),
        re.compile(r"^Post-processing"),
        re.compile(r"^Adding[ \t]fingerprints"),
    ]

    def execute(self, request: ActLogParserRequest) -> ActLogParserResponse:
        lines = request.log_lines
        jobs, _job_order = self._parse_jobs(lines)
        step_failures = self._parse_step_failures(lines)
        return ActLogParserResponse(jobs=jobs, step_failures=step_failures)

    def _parse_jobs(self, lines: Sequence[str]) -> tuple[list[JobResult], list[str]]:
        job_status: dict[str, str] = {}
        job_order: list[str] = []

        for line in lines:
            m = self._JOB_LINE_PATTERN.search(line)
            if not m:
                continue
            job_name = m.group(1)

            if job_name not in job_order:
                job_order.append(job_name)

            if "failed" in line:
                job_status[job_name] = "FAILED"
            else:
                job_status[job_name] = "PASSED"

        jobs = [
            JobResult(name=name, status=job_status.get(name, "UNKNOWN"))
            for name in job_order
        ]
        return jobs, job_order

    def _parse_step_failures(
        self, lines: Sequence[str], buf_max: int = 40
    ) -> list[StepFailure]:
        result: list[StepFailure] = []
        context_buf: list[str] = []
        current_job = ""
        pending_failure = False
        fail_jobs: list[str] = []
        fail_steps: list[str] = []
        fail_descs: list[str] = []
        fail_codes: list[str] = []

        for line in lines:
            context_buf.append(line)
            if len(context_buf) > buf_max:
                context_buf = context_buf[1:]

            job_m = self._JOB_PREFIX_PATTERN.search(line)
            if job_m:
                current_job = job_m.group(1)

            if pending_failure:
                if self._EXITCODE_PATTERN.search(line):
                    code = self._extract_exitcode(line)
                    if fail_codes:
                        fail_codes[-1] = code
                    pending_failure = False
                    continue

                if self._STEP_RUN_PATTERN.search(
                    line
                ) or self._STEP_SUCCESS_PATTERN.search(line):
                    pending_failure = False

            if not self._FAILURE_LINE_PATTERN.search(line):
                continue

            step_name = self._extract_step_name(line)
            error_lines = self._scan_context_backwards(
                context_buf, current_job, len(context_buf) - 2
            )
            brief_desc = self._extract_brief_description(error_lines)

            fail_jobs.append(current_job)
            fail_steps.append(step_name)
            fail_descs.append(brief_desc)
            fail_codes.append("")
            pending_failure = True

        for idx in range(len(fail_steps)):
            result.append(
                StepFailure(
                    job_name=fail_jobs[idx],
                    step_name=fail_steps[idx],
                    description=fail_descs[idx],
                    exit_code=fail_codes[idx],
                )
            )
        return result

    @staticmethod
    def _extract_step_name(line: str) -> str:
        step_name = line.split("\u274c")[-1]
        step_name = step_name.replace("Failure - ", "", 1).strip()
        bracket_idx = step_name.rfind(" [")
        if bracket_idx != -1:
            end_idx = step_name.find("]", bracket_idx)
            if end_idx != -1:
                step_name = step_name[:bracket_idx]
        return step_name

    def _scan_context_backwards(
        self, context_buf: Sequence[str], current_job: str, start_idx: int
    ) -> list[str]:
        error_lines: list[str] = []
        for i in range(start_idx, -1, -1):
            cb = context_buf[i]

            job_m = self._JOB_PREFIX_PATTERN.search(cb)
            if not job_m:
                continue
            if job_m.group(1) != current_job:
                break

            if self._STEP_SUCCESS_PATTERN.search(cb) or self._STEP_RUN_PATTERN.search(cb):
                break

            if self._PIPE_LINE_PATTERN.search(cb):
                content = re.sub(r"^[^|]*\|\s*", "", cb)
                if not content or content.isspace():
                    continue
                if self._is_boilerplate(content):
                    continue
                error_lines.insert(0, content)
                continue

            if self._ERROR_ANNOTATION_PATTERN.search(cb):
                content = re.sub(r".*::error::", "", cb)
                error_lines.insert(0, f"::error:: {content}")

        return error_lines

    def _is_boilerplate(self, content: str) -> bool:
        for pattern in self._BOILERPLATE_PATTERNS:
            if pattern.search(content):
                return True
        return False

    def _extract_brief_description(self, error_lines: Sequence[str]) -> str:
        if not error_lines:
            return ""

        error_keywords = re.compile(r"[Ee]rror|[Ff]atal|[Ff]ail|[Nn]ot[ \t][Ff]ound")
        for line in reversed(error_lines):
            if error_keywords.search(line):
                return line
        return error_lines[-1]

    @staticmethod
    def _extract_exitcode(line: str) -> str:
        m = re.search(r"exitcode\s*'([^']*)'", line)
        return m.group(1) if m else ""
