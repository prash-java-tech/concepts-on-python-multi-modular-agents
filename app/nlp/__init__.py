"""
app.nlp
=======

The natural-language layer that converts a user's free-form prompt into
one of the supported :class:`app.schemas.Operation` values.

We deliberately keep this layer small and dependency-light:

1. A curated synonym lexicon for each operation (fast, deterministic).
2. Symbol detection (``+``, ``-``, ``*``, ``/``, ``%``).
3. A fuzzy-match fallback (via ``rapidfuzz``) so typos like ``"substract"``
   or ``"multipl"`` still resolve correctly.

This is a classic *rule-based + fuzzy NLP intent classifier*. It is
fully offline, predictable, and good enough for a constrained domain
like arithmetic. The ``IntentClassifier`` exposes a single
``classify(prompt)`` method, so it can later be swapped for an
LLM-backed implementation without changing the rest of the codebase.
"""

from app.nlp.intent_classifier import IntentClassifier

__all__ = ["IntentClassifier"]
