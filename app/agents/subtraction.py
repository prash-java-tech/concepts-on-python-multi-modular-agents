"""
app.agents.subtraction
======================

Agent that performs left-associative subtraction:
``[a, b, c, d]`` -> ``((a - b) - c) - d``.
"""

from __future__ import annotations

from functools import reduce
from operator import sub
from typing import List

from app.agents.base import MathAgent
from app.schemas import Operation


class SubtractionAgent(MathAgent):
    """Subtracts every following number from the first."""

    operation = Operation.SUBTRACT
    name = "SubtractionAgent"
    symbol = "-"

    def _compute(self, numbers: List[float]) -> float:
        return reduce(sub, numbers)
