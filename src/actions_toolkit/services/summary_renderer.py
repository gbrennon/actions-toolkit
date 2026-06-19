from actions_toolkit.dtos.summary_dtos import (
    JobResult,
    StepFailure,
    SummaryRendererRequest,
    SummaryRendererResponse,
)


class SummaryRenderer:
    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    BLUE = "\033[0;34m"
    MAGENTA = "\033[0;35m"
    CYAN = "\033[0;36m"
    DIM = "\033[2m"
    NC = "\033[0m"

    def execute(self, request: SummaryRendererRequest) -> SummaryRendererResponse:
        sections: list[str] = []

        sections.append(self._render_header())
        sections.append(self._render_job_results(request.jobs))
        sections.append(
            self._render_step_failures(request.step_failures, request.detailed)
        )
        sections.append(self._render_error_details(request.errors))
        sections.append(self._render_summary_stats(request.jobs, request.step_failures))

        output = "\n".join(sections)

        if not request.color_enabled:
            import re

            output = re.sub(r"\x1b\[[0-9;]*m", "", output)

        failed_jobs = sum(1 for j in request.jobs if j.status == "FAILED")
        exit_code = 0 if (failed_jobs == 0 and len(request.step_failures) == 0) else 1

        return SummaryRendererResponse(output=output, exit_code=exit_code)

    def _render_header(self) -> str:
        box_line = "══════════════════════════════════════════════════════"
        return "\n".join(
            [
                f"{self.BLUE}╔{box_line}╗{self.NC}",
                f"{self.BLUE}║        ACT WORKFLOW EXECUTION SUMMARY                ║{self.NC}",
                f"{self.BLUE}╚{box_line}╝{self.NC}",
            ]
        )

    def _render_job_results(self, jobs: list[JobResult]) -> str:
        lines = [f"{self.BLUE}Job Results:{self.NC}"]

        if not jobs:
            lines.append(f"  {self.DIM}(no job outcomes found){self.NC}")
        else:
            for job in jobs:
                status = job.status
                if status == "FAILED":
                    lines.append(f"  {self.RED}✗ FAILED{self.NC}  {job.name}")
                elif status == "PASSED":
                    lines.append(f"  {self.GREEN}✓ PASSED{self.NC}  {job.name}")
                else:
                    lines.append(f"  {self.YELLOW}? UNKNOWN{self.NC} {job.name}")

        return "\n".join(lines)

    def _render_step_failures(
        self, step_failures: list[StepFailure], detailed: bool
    ) -> str:
        lines = [f"{self.YELLOW}Step Failures:{self.NC}"]

        if not step_failures:
            lines.append(f"  {self.DIM}(none){self.NC}")
            return "\n".join(lines)

        for sf in step_failures:
            line = (
                f"  {self.MAGENTA}▸{self.NC} "
                f"[{self.CYAN}{sf.job_name}{self.NC}] "
                f"{self.RED}{sf.step_name}{self.NC}"
            )
            if sf.exit_code:
                line += f" {self.DIM}(exit {sf.exit_code}){self.NC}"
            lines.append(line)

            if sf.description:
                lines.append(
                    f"    {self.DIM}└─{self.NC} {self.YELLOW}{sf.description}{self.NC}"
                )

        return "\n".join(lines)

    def _render_error_details(self, errors: list[str]) -> str:
        lines = [f"{self.YELLOW}Error Details:{self.NC}"]

        if not errors:
            lines.append(f"  {self.DIM}(none){self.NC}")
        else:
            for error in errors:
                lines.append(f"  {self.RED}•{self.NC} {error}")

        return "\n".join(lines)

    def _render_summary_stats(
        self, jobs: list[JobResult], step_failures: list[StepFailure]
    ) -> str:
        total_jobs = len(jobs)
        passed_jobs = sum(1 for j in jobs if j.status == "PASSED")
        failed_jobs = sum(1 for j in jobs if j.status == "FAILED")
        step_failure_count = len(step_failures)

        lines = [
            f"{self.BLUE}Summary:{self.NC}",
            f"  Total Jobs:    {total_jobs}",
            f"  {self.GREEN}Passed:{self.NC}        {passed_jobs}",
            f"  {self.RED}Failed:{self.NC}        {failed_jobs}",
            f"  {self.YELLOW}Step Failures:{self.NC} {step_failure_count}",
            "",
        ]

        if failed_jobs == 0 and step_failure_count == 0:
            lines.append(f"{self.GREEN}✓ All workflows passed!{self.NC}")
        else:
            lines.append(f"{self.RED}✗ Workflow execution had failures{self.NC}")

        return "\n".join(lines)
