"""
app
===

Top-level package for the multi-modular math-agents service.

The package is organised into three layers:

* ``app.agents`` - the specialised math agents and their dispatcher (router).
* ``app.nlp``    - the AI / NLP intent-classification layer that turns a
                   free-form user prompt into one of the supported operations.
* ``app.main``   - the FastAPI application that exposes the HTTP API.
* ``app.schemas``- Pydantic request / response models shared across layers.
"""

__version__ = "0.1.0"
