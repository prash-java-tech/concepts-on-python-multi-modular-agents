"""
app.main
========

FastAPI entry point.

Endpoints
---------
* ``GET  /``           - Service banner with version and link to docs.
* ``GET  /health``     - Liveness probe (returns ``{"status": "ok"}``).
* ``GET  /operations`` - Lists the operations the router can dispatch to.
* ``POST /calculate``  - Main endpoint. Accepts a free-form prompt plus
                         a list of numbers, classifies the intent, and
                         dispatches to the matching agent.

Run locally with::

    uvicorn app.main:app --reload
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, status

from app import __version__
from app.agents.router import AgentRouter, UnknownIntentError
from app.schemas import CalculateRequest, CalculateResponse, Operation


# --------------------------------------------------------------------- #
# Application factory                                                   #
# --------------------------------------------------------------------- #
def create_app() -> FastAPI:
    """Build and return the FastAPI application.

    Using a factory keeps the module import side-effect free, which
    makes testing and embedding the app in other ASGI servers easier.
    """
    application = FastAPI(
        title="Multi-Modular Math Agents",
        version=__version__,
        description=(
            "A FastAPI service that uses an NLP intent classifier to "
            "route a natural-language prompt to one of five specialised "
            "math agents (addition, subtraction, multiplication, "
            "division, modulo)."
        ),
    )

    # The router is built once and reused across requests. It is
    # stateless and thread-safe.
    router = AgentRouter()

    # ----------------------------------------------------------------- #
    # Dependency providers                                              #
    # ----------------------------------------------------------------- #
    def get_router() -> AgentRouter:
        """Dependency-injection hook so tests can swap the router."""
        return router

    # ----------------------------------------------------------------- #
    # Routes                                                            #
    # ----------------------------------------------------------------- #
    @application.get("/", tags=["meta"])
    def root() -> dict:
        """Root banner so a browser hit gives something useful."""
        return {
            "service": "Multi-Modular Math Agents",
            "version": __version__,
            "docs": "/docs",
            "endpoints": ["/health", "/operations", "/calculate"],
        }

    @application.get("/health", tags=["meta"])
    def health() -> dict:
        """Trivial liveness probe for load balancers / k8s."""
        return {"status": "ok"}

    @application.get(
        "/operations",
        tags=["meta"],
        response_model=list[Operation],
    )
    def list_operations(
        router: AgentRouter = Depends(get_router),
    ) -> list[Operation]:
        """Return the operations this deployment can handle."""
        return router.supported_operations

    @application.post(
        "/calculate",
        tags=["calculate"],
        response_model=CalculateResponse,
        summary="Run a math operation chosen from the prompt",
    )
    def calculate(
        payload: CalculateRequest,
        router: AgentRouter = Depends(get_router),
    ) -> CalculateResponse:
        """Classify the prompt and dispatch to the matching math agent.

        The endpoint translates the router's exceptions to HTTP errors:

        * Unknown intent -> ``422 Unprocessable Entity``
        * Bad inputs (e.g. divide by zero) -> ``400 Bad Request``
        """
        try:
            routed = router.route(payload.prompt, payload.numbers)
        except UnknownIntentError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        except ValueError as exc:
            # Raised by an agent for bad inputs - keep the agent's
            # message, which is already user-facing.
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        return CalculateResponse(
            operation=routed.agent_result.operation,
            agent=routed.agent_name,
            inputs=routed.agent_result.inputs,
            result=routed.agent_result.result,
            explanation=routed.agent_result.explanation,
            confidence=routed.intent.confidence,
        )

    return application


# Module-level ASGI app used by ``uvicorn app.main:app``.
app = create_app()
