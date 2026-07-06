from actions_toolkit.dtos.ephemeral_dtos import (
    ActCommandBuilderRequest,
    ActCommandBuilderResponse,
)


class ActCommandBuilder:
    def execute(self, request: ActCommandBuilderRequest) -> ActCommandBuilderResponse:
        cmd: list[str] = [
            "act",
            "--container-daemon-socket",
            request.container_socket,
            "--rm",
            "--bind",
        ]

        if request.workflow:
            cmd.extend(["-W", request.workflow])

        if request.job:
            cmd.extend(["-j", request.job])

        if request.event:
            cmd.append(request.event)

        for input_val in request.inputs:
            cmd.extend(["-i", input_val])

        for secret in request.secrets:
            cmd.extend(["-s", secret])

        cmd.extend(request.extra_args)

        return ActCommandBuilderResponse(command=cmd)
