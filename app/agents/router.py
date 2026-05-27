"""
app.agents.router
=================

The :class:`AgentRouter` is the heart of the system. It owns a registry
of math agents and uses an :class:`IntentClassifier` to decide which
agent should handle a given prompt.

This is the only component that knows about *all* the agents - every
other layer (FastAPI, individual agents) stays decoupled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional

from app.agents.addition import AdditionAgent
from app.agents.base import AgentResult, MathAgent
from app.agents.division import DivisionAgent
from app.agents.modulo import ModuloAgent
from app.agents.multiplication import MultiplicationAgent
from app.agents.subtraction import SubtractionAgent
from app.nlp.intent_classifier import IntentClassifier
from app.schemas import IntentMatch, Operation


@dataclass(frozen=True)
class RoutedResult:
    """Bundle of everything the API layer needs to build a response."""

    intent: IntentMatch
    agent_result: AgentResult
    agent_name: str


class UnknownIntentError(ValueError):
    """Raised when the classifier cannot map the prompt to an operation."""


class AgentRouter:
    """Routes (prompt, numbers) tuples to the appropriate math agent.

    Parameters
    ----------
    agents:
        Optional iterable of agent instances. When omitted, the router
        is built with the five default agents (add / sub / mul / div /
        mod). Inject a custom list to enable / disable agents in tests
        or alternative deployments.
    classifier:
        Optional :class:`IntentClassifier` instance. The default is
        sufficient for production; tests can pass a stub.
    """

    def __init__(
        self,
        agents: Optional[Iterable[MathAgent]] = None,
        classifier: Optional[IntentClassifier] = None,
    ) -> None:
        if agents is None:
            agents = [
                AdditionAgent(),
                SubtractionAgent(),
                MultiplicationAgent(),
                DivisionAgent(),
                ModuloAgent(),
            ]
        # Build the lookup table once at construction time.
        self._registry: Dict[Operation, MathAgent] = {
            agent.operation: agent for agent in agents
        }
        self._classifier = classifier or IntentClassifier()

    # ------------------------------------------------------------------ #
    # Public API                                                         #
    # ------------------------------------------------------------------ #
    @property
    def supported_operations(self) -> List[Operation]:
        """List of operations this router can dispatch to."""
        return list(self._registry.keys())

    def route(self, prompt: str, numbers: List[float]) -> RoutedResult:
        """Classify the prompt, dispatch to the matching agent, return both.

        Raises
        ------
        UnknownIntentError
            When the classifier returns no match.
        ValueError
            When the chosen agent rejects the inputs (e.g. divide by 0).
        """
        intent = self._classifier.classify(prompt)
        if intent is None:
            raise UnknownIntentError(
                "Could not determine which math operation to perform. "
                "Try keywords like 'add', 'subtract', 'multiply', "
                "'divide' or 'modulo'."
            )

        agent = self._registry.get(intent.operation)
        if agent is None:
            # Defensive: the classifier returned an operation we don't
            # have an agent for. Treat as unknown intent.
            raise UnknownIntentError(
                f"Operation '{intent.operation.value}' is recognised "
                f"but not currently supported by this deployment."
            )

        agent_result = agent.run(numbers)
        return RoutedResult(
            intent=intent,
            agent_result=agent_result,
            agent_name=agent.name,
        )
