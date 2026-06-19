from dataclasses import dataclass


@dataclass
class StepFailure:
    job_name: str
    step_name: str
    description: str
    exit_code: str
