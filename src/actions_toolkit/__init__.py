import sys


def _print_usage() -> None:
    print("Usage: actions-toolkit <subcommand> [options]", file=sys.stderr)
    print(file=sys.stderr)
    print("Subcommands:", file=sys.stderr)
    print(
        "  summary      Parse act output and display failure summaries", file=sys.stderr
    )
    print("  ephemeral    Run act from an ephemeral repository copy", file=sys.stderr)
    print(file=sys.stderr)
    print(
        "Run 'actions-toolkit <subcommand> --help' for more information.", file=sys.stderr
    )


def main() -> None:
    if len(sys.argv) < 2:
        _print_usage()
        sys.exit(1)

    subcommand = sys.argv[1]
    remaining_args = sys.argv[2:]

    if subcommand == "summary":
        from actions_toolkit.presentation.summary_cli import SummaryCli

        SummaryCli.execute(remaining_args)
    elif subcommand == "ephemeral":
        from actions_toolkit.presentation.ephemeral_cli import EphemeralCli

        EphemeralCli.execute(remaining_args)
    elif subcommand in ("-h", "--help"):
        _print_usage()
        sys.exit(0)
    else:
        print(f"Unknown subcommand: {subcommand}", file=sys.stderr)
        _print_usage()
        sys.exit(1)
