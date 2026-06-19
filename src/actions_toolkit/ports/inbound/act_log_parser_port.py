from typing import Protocol

from actions_toolkit.dtos.summary_dtos import ActLogParserRequest, ActLogParserResponse


class ActLogParserPort(Protocol):
    def execute(self, request: ActLogParserRequest) -> ActLogParserResponse: ...
