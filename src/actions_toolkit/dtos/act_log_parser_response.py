from dataclasses import dataclass, field

from actions_toolkit.dtos.job_result import JobResult
from actions_toolkit.dtos.step_failure import StepFailure


@dataclass
class ActLogParserResponse:
    jobs: list[JobResult] = field(default_factory=list[JobResult])
    step_failures: list[StepFailure] = field(default_factory=list[StepFailure])
