from dataclasses import dataclass


@dataclass
class SummaryRendererRequest:
    jobs: list[JobResult]
    step_failures: list[StepFailure]
    errors: list[str]
    detailed: bool = False
    color_enabled: bool = True
