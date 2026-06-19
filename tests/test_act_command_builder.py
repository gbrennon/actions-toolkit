"""Unit tests for ActCommandBuilder."""

from actions_toolkit.dtos.ephemeral_dtos import ActCommandBuilderRequest
from actions_toolkit.services.act_command_builder import ActCommandBuilder


def test_build_basic_command() -> None:
    """Verify basic act command is built correctly."""
    builder = ActCommandBuilder()
    response = builder.execute(
        ActCommandBuilderRequest(
            container_socket="unix:///var/run/podman.sock",
        )
    )
    cmd = response.command
    assert cmd[0] == "act"
    assert "--container-daemon-socket" in cmd
    assert "--rm" in cmd
    assert "--bind" in cmd


def test_build_full_command() -> None:
    """Verify full act command with all optional parameters."""
    builder = ActCommandBuilder()
    response = builder.execute(
        ActCommandBuilderRequest(
            container_socket="unix:///var/run/docker.sock",
            workflow=".github/workflows/ci.yml",
            job="test",
            event="push",
            inputs=["env=staging", "version=1.0"],
            secrets=["TOKEN=abc", "KEY=xyz"],
            extra_args=["--verbose", "--reuse"],
        )
    )
    cmd = response.command
    assert cmd == [
        "act",
        "--container-daemon-socket",
        "unix:///var/run/docker.sock",
        "--rm",
        "--bind",
        "-W",
        ".github/workflows/ci.yml",
        "-j",
        "test",
        "push",
        "-i",
        "env=staging",
        "-i",
        "version=1.0",
        "-s",
        "TOKEN=abc",
        "-s",
        "KEY=xyz",
        "--verbose",
        "--reuse",
    ]


def test_build_minimal_command() -> None:
    """Verify command with no optional flags."""
    builder = ActCommandBuilder()
    response = builder.execute(
        ActCommandBuilderRequest(
            container_socket="unix:///tmp/sock",
        )
    )
    cmd = response.command
    assert len(cmd) == 5  # act + 4 fixed flags


def test_workflow_flag() -> None:
    """Verify -W flag only appears when workflow is set."""
    builder = ActCommandBuilder()
    resp_with = builder.execute(
        ActCommandBuilderRequest(
            container_socket="x",
            workflow=".github/workflows/ci.yml",
        )
    )
    assert "-W" in resp_with.command

    resp_without = builder.execute(ActCommandBuilderRequest(container_socket="x"))
    assert "-W" not in resp_without.command
