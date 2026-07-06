"""
Summary output port interface.

This port provides methods for generating and producing various types
of summaries (diff, commit, PR) to external outputs like files or stdout.
"""

from abc import ABC, abstractmethod


class SummaryOutputPort(ABC):
    """
    Abstract base class for summary generation and output operations.

    These methods represent the contract that implementations must fulfill
    to produce summaries of git operations and differences.
    """

    @abstractmethod
    def generate_diff_summary(self, base_ref: str, target_ref: str) -> str:
        """
        Generate a diff summary between two references.

        Args:
            base_ref: The base reference (branch, tag, etc.).
            target_ref: The target reference to compare against base.

        Returns:
            String containing the diff summary.
        """
        pass

    @abstractmethod
    def generate_commit_summary(self, commit_sha: str) -> str:
        """
        Generate a summary for a specific commit.

        Args:
            commit_sha: The commit SHA to generate summary for.

        Returns:
            String containing the commit summary.
        """
        pass

    @abstractmethod
    def generate_pr_summary(self, pr_number: int) -> str:
        """
        Generate a summary for a PR (if available in the repository).

        Args:
            pr_number: The PR number.

        Returns:
            String containing the PR summary (or error message if PRs unavailable).
        """
        pass

    @abstractmethod
    def output_to_stdout(self) -> None:
        """
        Output the generated summary to stdout.
        """
        pass

    @abstractmethod
    def output_to_file(self, filename: str) -> None:
        """
        Output the generated summary to a file.

        Args:
            filename: The filename to write the summary to.
        """
        pass
