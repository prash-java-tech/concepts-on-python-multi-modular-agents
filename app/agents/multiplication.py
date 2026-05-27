"""
app.agents.multiplication
=========================

Agent that multiplies two or more numbers.
"""

from __future__ import annotations

from functools import reduce
from operator import mul
from typing import List

from app.agents.base import MathAgent
from app.schemas import Operation


class MultiplicationAgent(MathAgent):
    """Multiplies every number in the input list."""

    operation = Operation.MULTIPLY
    name = "MultiplicationAgent"
    symbol = "*"

    def _compute(self, numbers: List[float]) -> float:
        return reduce(mul, numbers)
