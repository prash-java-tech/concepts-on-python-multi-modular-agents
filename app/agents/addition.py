"""
app.agents.addition
===================

Agent that adds two or more numbers together.

The agent owns nothing but the math - validation and result formatting
are inherited from :class:`app.agents.base.MathAgent`.
"""

from __future__ import annotations

from functools import reduce
from operator import add
from typing import List

from app.agents.base import MathAgent
from app.schemas import Operation


class AdditionAgent(MathAgent):
    """Sums every number in the input list."""

    operation = Operation.ADD
    name = "AdditionAgent"
    symbol = "+"

    def _compute(self, numbers: List[float]) -> float:
        # ``reduce(add, ...)`` keeps the implementation explicit and works
        # for any number of operands without special-casing length 2.
        return reduce(add, numbers)
