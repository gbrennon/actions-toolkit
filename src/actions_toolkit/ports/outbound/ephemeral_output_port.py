"""
Ephemeral output port interface.

This port provides methods for interacting with ephemeral repository services,
such as creating, configuring, and managing ephemeral repositories.
"""

from abc import ABC, abstractmethod


class EphemeralOutputPort(ABC):
    """
    Abstract base class for ephemeral repository service operations.

    These methods represent the contract that implementations must fulfill
    to provide ephemeral repository services to the application.
    """

    @abstractmethod
    def create_ephemeral_branches(self, branches: list[str]) -> None:
        """
        Create the specified branches in the ephemeral repository.

        Args:
            branches: List of branch names to create.
        """
        pass

    @abstractmethod
    def checkout_ref(self, ref: str) -> None:
        """
        Checkout the specified git reference (branch, tag, etc.).

        Args:
            ref: The git reference to checkout.
        """
        pass

    @abstractmethod
    def commit_changes(self, message: str) -> None:
        """
        Commit changes to the ephemeral repository.

        Args:
            message: The commit message.
        """
        pass
