"""
app.agents.modulo
=================

Agent that performs left-associative modulo (remainder) and rejects
modulo-by-zero with a clear error message.
"""

from __future__ import annotations

from functools import reduce
from typing import List

from app.agents.base import MathAgent
from app.schemas import Operation


class ModuloAgent(MathAgent):
    """Computes the remainder of the first number divided by the rest."""

    operation = Operation.MODULO
    name = "ModuloAgent"
    symbol = "%"

    def _compute(self, numbers: List[float]) -> float:
        for divisor in numbers[1:]:
            if divisor == 0:
                raise ValueError("Modulo by zero is not allowed.")
        return reduce(lambda acc, x: acc % x, numbers)
