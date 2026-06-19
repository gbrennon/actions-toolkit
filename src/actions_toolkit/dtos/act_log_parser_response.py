from dataclasses import dataclass, field


@dataclass
class ActLogParserResponse:
    jobs: list[JobResult] = field(default_factory=list)
    step_failures: list[StepFailure] = field(default_factory=list)
