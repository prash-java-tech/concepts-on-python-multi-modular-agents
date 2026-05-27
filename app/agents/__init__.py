"""
app.agents
==========

Each agent is a small, single-responsibility class that knows how to
perform one math operation. They all derive from
:class:`app.agents.base.MathAgent` so the router can treat them
uniformly.

Public exports
--------------
* ``MathAgent``           - abstract base class
* ``AdditionAgent``       - sums numbers
* ``SubtractionAgent``    - left-folds subtraction
* ``MultiplicationAgent`` - multiplies numbers
* ``DivisionAgent``       - left-folds division (rejects /0)
* ``ModuloAgent``         - left-folds modulo   (rejects %0)
* ``AgentRouter``         - dispatches a prompt + numbers to the right agent
"""

from app.agents.base import MathAgent
from app.agents.addition import AdditionAgent
from app.agents.subtraction import SubtractionAgent
from app.agents.multiplication import MultiplicationAgent
from app.agents.division import DivisionAgent
from app.agents.modulo import ModuloAgent
from app.agents.router import AgentRouter

__all__ = [
    "MathAgent",
    "AdditionAgent",
    "SubtractionAgent",
    "MultiplicationAgent",
    "DivisionAgent",
    "ModuloAgent",
    "AgentRouter",
]
