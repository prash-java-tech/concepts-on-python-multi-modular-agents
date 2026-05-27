"""
app.schemas
===========

Pydantic models that define the public request / response contract of the
API as well as the internal data structures exchanged between the router
and the individual agents.

Keeping these in a single module makes the API contract easy to reason
about and lets every layer (FastAPI, router, agents) share the same
validated types.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class Operation(str, Enum):
    """Enumeration of the math operations supported by the system.

    Each value matches the ``name`` attribute of the corresponding agent
    so the router can look agents up by ``Operation`` directly.
    """

    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"
    DIVIDE = "divide"
    MODULO = "modulo"


class CalculateRequest(BaseModel):
    """Inbound payload for ``POST /calculate``.

    Attributes
    ----------
    prompt:
        Free-form natural-language instruction from the user, e.g.
        ``"please add these for me"`` or ``"what's the remainder?"``.
        The NLP intent classifier inspects this string to decide which
        agent should handle the request.
    numbers:
        Ordered list of numbers the chosen agent will operate on.
        At least two numbers are required.
    """

    prompt: str = Field(
        ...,
        min_length=1,
        description="Natural-language instruction describing what to do "
                    "with the supplied numbers.",
        examples=["add these numbers", "divide the first by the second"],
    )
    numbers: List[float] = Field(
        ...,
        min_length=2,
        description="Numbers the selected agent will operate on, in order.",
        examples=[[10, 3]],
    )


class CalculateResponse(BaseModel):
    """Outbound payload for ``POST /calculate``."""

    operation: Operation = Field(
        ..., description="The operation that was selected by the router."
    )
    agent: str = Field(
        ..., description="Human-readable name of the agent that executed the work."
    )
    inputs: List[float] = Field(
        ..., description="The numbers that were passed to the agent."
    )
    result: float = Field(
        ..., description="The numeric result produced by the agent."
    )
    explanation: str = Field(
        ..., description="A short, human-readable description of what was computed."
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score (0..1) returned by the intent classifier "
                    "for the chosen operation.",
    )


class IntentMatch(BaseModel):
    """Internal model returned by the NLP intent classifier."""

    operation: Operation
    confidence: float = Field(ge=0.0, le=1.0)
    matched_term: Optional[str] = Field(
        default=None,
        description="The keyword / symbol from the prompt that triggered the match.",
    )
