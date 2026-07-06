from dataclasses import dataclass

from actions_toolkit.dtos.job_result import JobResult
from actions_toolkit.dtos.step_failure import StepFailure


@dataclass
class SummaryRendererRequest:
    jobs: list[JobResult]
    step_failures: list[StepFailure]
    errors: list[str]
    detailed: bool = False
    color_enabled: bool = True
