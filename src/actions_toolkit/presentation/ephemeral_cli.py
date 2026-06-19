import argparse
import os
import signal
import sys
from pathlib import Path

from actions_toolkit.adapters.file_system import FileSystemAdapter
from actions_toolkit.adapters.stdout import StdoutAdapter
from actions_toolkit.adapters.subprocess_runner import SubprocessAdapter
from actions_toolkit.dtos.ephemeral_dtos import (
    ActCommandBuilderRequest,
    EphemeralRepoRequest,
)
from actions_toolkit.services.act_command_builder import ActCommandBuilder
from actions_toolkit.services.ephemeral_repo import EphemeralRepoService
from actions_toolkit.services.git_worktree_converter import GitWorktreeConverter


class EphemeralCli:
    @staticmethod
    def _default_container_engine() -> str:
        return os.environ.get("ACT_CONTAINER_ENGINE", "podman")

    @staticmethod
    def _preserve_default() -> bool:
        return os.environ.get("CLEANUP_ON_EXIT", "true").lower() != "true"

    @staticmethod
    def _container_socket(engine: str) -> str:
        if engine == "podman":
            return os.environ.get(
                "PODMAN_SOCK",
                f"unix:///run/user/{os.getuid()}/podman/podman.sock",
            )
        if engine == "docker":
            return os.environ.get(
                "DOCKER_SOCK",
                "unix:///var/run/docker.sock",
            )
        raise ValueError(
            f"Unknown container engine '{engine}' (expected podman or docker)"
        )

    @staticmethod
    def build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="actions-toolkit ephemeral",
            description=(
                "Run GitHub Actions locally using act from an ephemeral "
                "copy of a repository."
            ),
        )
        parser.add_argument(
            "-w",
            "--workflow",
            help="Workflow file to run",
        )
        parser.add_argument(
            "-j",
            "--job",
            help="Job ID to run",
        )
        parser.add_argument(
            "-e",
            "--event",
            help="GitHub event name",
        )
        parser.add_argument(
            "-i",
            "--input",
            action="append",
            dest="inputs",
            default=[],
            metavar="KEY=VALUE",
            help="Workflow input (repeatable)",
        )
        parser.add_argument(
            "-s",
            "--secret",
            action="append",
            dest="secrets",
            default=[],
            metavar="KEY=VALUE",
            help="Secret (repeatable)",
        )
        parser.add_argument(
            "-c",
            "--container",
            metavar="ENGINE",
            default=EphemeralCli._default_container_engine(),
            choices=["podman", "docker"],
            help="Container engine: podman|docker (default: podman)",
        )
        parser.add_argument(
            "--no-cleanup",
            action="store_true",
            default=EphemeralCli._preserve_default(),
            help="Preserve temp directory after execution",
        )
        parser.add_argument(
            "source_repo",
            nargs="?",
            help="Path to the source repository",
        )
        parser.add_argument(
            "act_args",
            nargs=argparse.REMAINDER,
            help="Arguments to forward to act (after -- separator)",
        )
        return parser

    @staticmethod
    def execute(args: list[str] | None = None) -> None:
        parser = EphemeralCli.build_parser()
        parsed = parser.parse_args(args)

        if not parsed.source_repo:
            parser.print_usage(sys.stderr)
            print("error: source repository path is required", file=sys.stderr)
            sys.exit(1)

        source_path = Path(parsed.source_repo)
        if not source_path.exists():
            print(
                f"error: repository path does not exist: {parsed.source_repo}",
                file=sys.stderr,
            )
            sys.exit(1)

        if not (source_path / ".git").exists():
            print(
                f"error: '{parsed.source_repo}' is not a git repository", file=sys.stderr
            )
            sys.exit(1)

        source_path = source_path.resolve()

        try:
            container_socket = EphemeralCli._container_socket(parsed.container)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            sys.exit(1)

        fs = FileSystemAdapter()
        subprocess_runner = SubprocessAdapter()
        stdout = StdoutAdapter()

        worktree_converter = GitWorktreeConverter(fs=fs, subprocess=subprocess_runner)

        repo_service = EphemeralRepoService(
            fs=fs,
            subprocess=subprocess_runner,
            output=stdout,
            worktree_converter=worktree_converter,
        )

        repo_response = repo_service.execute(
            EphemeralRepoRequest(
                source_repo=str(source_path),
                preserve=parsed.no_cleanup,
            )
        )
        temp_dir = Path(repo_response.temp_dir)

        def _cleanup(*_args: object) -> None:
            repo_service.cleanup(preserve=parsed.no_cleanup)
            sys.exit(130)

        signal.signal(signal.SIGINT, _cleanup)
        signal.signal(signal.SIGTERM, _cleanup)

        try:
            builder = ActCommandBuilder()
            cmd_response = builder.execute(
                ActCommandBuilderRequest(
                    container_socket=container_socket,
                    workflow=parsed.workflow or None,
                    job=parsed.job or None,
                    event=parsed.event or None,
                    inputs=parsed.inputs,
                    secrets=parsed.secrets,
                    extra_args=parsed.act_args,
                )
            )
            act_cmd = cmd_response.command

            print(f"Working directory: {temp_dir}")
            print("Running:")
            print(" ".join(f"'{arg}'" if " " in arg else arg for arg in act_cmd))
            print()

            os.chdir(temp_dir)
            os.execvp(act_cmd[0], act_cmd)

        finally:
            repo_service.cleanup(preserve=parsed.no_cleanup)


if __name__ == "__main__":
    EphemeralCli.execute()
