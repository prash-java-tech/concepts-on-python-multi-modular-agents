"""
app.agents.division
===================

Agent that performs left-associative division and rejects division by
zero with a clear error message.
"""

from __future__ import annotations

from functools import reduce
from typing import List

from app.agents.base import MathAgent
from app.schemas import Operation


class DivisionAgent(MathAgent):
    """Divides the first number by every following number, in order."""

    operation = Operation.DIVIDE
    name = "DivisionAgent"
    symbol = "/"

    def _compute(self, numbers: List[float]) -> float:
        # Validate divisors before reducing, so we surface a precise error
        # instead of a generic ZeroDivisionError from the runtime.
        for divisor in numbers[1:]:
            if divisor == 0:
                raise ValueError("Division by zero is not allowed.")
        return reduce(lambda acc, x: acc / x, numbers)
