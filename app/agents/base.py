"""
app.agents.base
===============

Abstract base class shared by every math agent.

Why an ABC?
-----------
The router does not need to know *what* operation an agent performs - it
only needs a uniform interface to call. Defining a single ``MathAgent``
contract lets us:

* Add new agents (e.g. ``ExponentAgent``) without touching the router.
* Validate inputs in one place (the base class) instead of duplicating
  guards in every subclass.
* Return a consistent result envelope (operation, inputs, result,
  explanation) that the API layer can serialise directly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List

from app.schemas import Operation


@dataclass(frozen=True)
class AgentResult:
    """Immutable value object returned by every agent's ``run`` method."""

    operation: Operation
    inputs: List[float]
    result: float
    explanation: str


class MathAgent(ABC):
    """Abstract base class for all math agents.

    Subclasses must declare two class attributes:

    * ``operation`` - the :class:`Operation` enum value the agent handles.
    * ``name``      - a human-readable name (used for logging / responses).

    They must also implement :meth:`_compute`, which receives the
    already-validated list of numbers and returns a single ``float``.
    """

    #: The :class:`Operation` this agent handles. Subclasses must override.
    operation: Operation
    #: Human-readable agent name. Subclasses must override.
    name: str
    #: Operator symbol used inside ``explanation`` strings. Subclasses override.
    symbol: str

    # ------------------------------------------------------------------ #
    # Public API                                                         #
    # ------------------------------------------------------------------ #
    def run(self, numbers: List[float]) -> AgentResult:
        """Validate inputs, compute the result and return an ``AgentResult``.

        Parameters
        ----------
        numbers:
            The list of operands. Must contain at least two values.

        Raises
        ------
        ValueError
            If fewer than two numbers are supplied.
        """
        self._validate(numbers)
        result = self._compute(numbers)
        explanation = self._format_explanation(numbers, result)
        return AgentResult(
            operation=self.operation,
            inputs=list(numbers),
            result=result,
            explanation=explanation,
        )

    # ------------------------------------------------------------------ #
    # Hooks for subclasses                                               #
    # ------------------------------------------------------------------ #
    @abstractmethod
    def _compute(self, numbers: List[float]) -> float:
        """Perform the actual math. Must be implemented by every subclass."""

    # ------------------------------------------------------------------ #
    # Internal helpers                                                   #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate(numbers: List[float]) -> None:
        """Guard rail: every agent expects at least two operands."""
        if len(numbers) < 2:
            raise ValueError(
                "At least two numbers are required to perform a calculation."
            )

    def _format_explanation(self, numbers: List[float], result: float) -> str:
        """Produce a human-readable description like ``"10 + 3 + 2 = 15"``."""
        joined = f" {self.symbol} ".join(_pretty(n) for n in numbers)
        return f"{joined} = {_pretty(result)}"


def _pretty(value: float) -> str:
    """Render ``2.0`` as ``"2"`` but keep ``2.5`` intact - nicer for users."""
    if value == int(value):
        return str(int(value))
    return str(value)
