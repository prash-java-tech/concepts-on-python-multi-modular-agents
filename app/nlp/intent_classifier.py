"""
app.nlp.intent_classifier
=========================

Lightweight intent classifier that decides which math :class:`Operation`
a user prompt is asking for.

Pipeline
--------
1. **Normalise** the prompt (lower-case, strip punctuation that isn't a
   math symbol).
2. **Symbol scan** - if a math symbol such as ``+`` or ``%`` appears in
   the prompt we trust it (highest confidence).
3. **Keyword scan** - look for any exact synonym from the curated
   lexicon (high confidence).
4. **Fuzzy fallback** - use ``rapidfuzz.process.extractOne`` to find
   the closest synonym in the lexicon for typo tolerance
   (medium confidence, only accepted above a threshold).
5. If nothing crosses the threshold we return ``None`` so the caller
   can raise a 422 with a helpful message.

The classifier is intentionally stateless and side-effect-free, so it
is trivially unit-testable and safe to share across requests.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process

from app.schemas import IntentMatch, Operation


# --------------------------------------------------------------------- #
# Lexicon                                                               #
# --------------------------------------------------------------------- #
# Each operation maps to a list of natural-language *synonyms* a user
# might type. Order is irrelevant; matching is case-insensitive and
# tokenised on word boundaries.
_SYNONYMS: Dict[Operation, List[str]] = {
    Operation.ADD: [
        "add", "addition", "plus", "sum", "total", "combine", "increase by",
    ],
    Operation.SUBTRACT: [
        "subtract", "subtraction", "minus", "difference", "deduct",
        "take away", "less",
    ],
    Operation.MULTIPLY: [
        "multiply", "multiplication", "times", "product", "x", "into",
    ],
    Operation.DIVIDE: [
        "divide", "division", "divided by", "over", "quotient", "split",
    ],
    Operation.MODULO: [
        "modulo", "mod", "remainder", "modulus",
    ],
}

# Math symbols are checked first because they are unambiguous.
# Note: ``-`` is *not* listed here because a leading minus could be a
# negative number ("compute -5 plus 2"). We rely on the keyword "minus"
# instead, which is unambiguous.
_SYMBOLS: Dict[str, Operation] = {
    "+": Operation.ADD,
    "*": Operation.MULTIPLY,
    "x": Operation.MULTIPLY,   # also handled as a keyword, kept for clarity
    "/": Operation.DIVIDE,
    "%": Operation.MODULO,
}

# Confidence levels emitted by the classifier.
_CONFIDENCE_SYMBOL = 0.99
_CONFIDENCE_KEYWORD = 0.95
_CONFIDENCE_FUZZY_FLOOR = 0.60   # below this we refuse to guess

# Minimum rapidfuzz partial-ratio score (0..100) we will accept.
_FUZZY_THRESHOLD = 75


@dataclass(frozen=True)
class _LexiconEntry:
    """Internal helper that keeps a synonym tied to its operation."""

    term: str
    operation: Operation


def _build_flat_lexicon() -> List[_LexiconEntry]:
    """Flatten ``_SYNONYMS`` for use with ``rapidfuzz.process.extractOne``."""
    return [
        _LexiconEntry(term=term, operation=op)
        for op, terms in _SYNONYMS.items()
        for term in terms
    ]


_FLAT_LEXICON = _build_flat_lexicon()
_FLAT_TERMS = [entry.term for entry in _FLAT_LEXICON]


# --------------------------------------------------------------------- #
# Classifier                                                            #
# --------------------------------------------------------------------- #
class IntentClassifier:
    """Decide which :class:`Operation` a user prompt is asking for."""

    # Pre-compiled regex used to tokenise prompts on word boundaries while
    # preserving math symbols.
    _TOKEN_RE = re.compile(r"[A-Za-z]+|[+\-*/%x]")

    def classify(self, prompt: str) -> Optional[IntentMatch]:
        """Return an :class:`IntentMatch` or ``None`` if no operation found.

        The method never raises - callers decide how to react when the
        classifier is unsure (typically by returning HTTP 422).
        """
        if not prompt or not prompt.strip():
            return None

        normalised = prompt.lower().strip()

        # 1. Exact symbol detection -------------------------------------
        symbol_match = self._match_symbol(normalised)
        if symbol_match is not None:
            op, sym = symbol_match
            return IntentMatch(
                operation=op,
                confidence=_CONFIDENCE_SYMBOL,
                matched_term=sym,
            )

        # 2. Exact keyword detection ------------------------------------
        keyword_match = self._match_keyword(normalised)
        if keyword_match is not None:
            op, term = keyword_match
            return IntentMatch(
                operation=op,
                confidence=_CONFIDENCE_KEYWORD,
                matched_term=term,
            )

        # 3. Fuzzy fallback ---------------------------------------------
        fuzzy_match = self._match_fuzzy(normalised)
        if fuzzy_match is not None:
            entry, score = fuzzy_match
            # Map rapidfuzz's 0..100 to a 0..1 confidence, but cap so it
            # never beats an exact keyword match.
            confidence = max(_CONFIDENCE_FUZZY_FLOOR, min(score / 100.0, 0.94))
            return IntentMatch(
                operation=entry.operation,
                confidence=confidence,
                matched_term=entry.term,
            )

        return None

    # ------------------------------------------------------------------ #
    # Stage helpers                                                      #
    # ------------------------------------------------------------------ #
    def _match_symbol(self, prompt: str) -> Optional[Tuple[Operation, str]]:
        """Return the first math symbol found in the prompt, if any."""
        for symbol, op in _SYMBOLS.items():
            # ``x`` must be a standalone token, otherwise "exit" or
            # "approximate" would falsely match multiplication.
            if symbol == "x":
                if re.search(r"\bx\b", prompt):
                    return op, symbol
            elif symbol in prompt:
                return op, symbol
        return None

    def _match_keyword(self, prompt: str) -> Optional[Tuple[Operation, str]]:
        """Return the first lexicon synonym that occurs in the prompt."""
        # Sort by descending term length so multi-word terms like
        # "divided by" win over the single word "by".
        for entry in sorted(_FLAT_LEXICON, key=lambda e: -len(e.term)):
            pattern = r"\b" + re.escape(entry.term) + r"\b"
            if re.search(pattern, prompt):
                return entry.operation, entry.term
        return None

    def _match_fuzzy(
        self, prompt: str
    ) -> Optional[Tuple[_LexiconEntry, float]]:
        """Use ``rapidfuzz`` to find the closest synonym above threshold."""
        # ``partial_ratio`` lets a short synonym ("mod") match against a
        # longer prompt ("compute the moudlus please") with high score
        # even when there's a typo.
        best = process.extractOne(
            prompt,
            _FLAT_TERMS,
            scorer=fuzz.partial_ratio,
        )
        if best is None:
            return None

        term, score, index = best
        if score < _FUZZY_THRESHOLD:
            return None

        return _FLAT_LEXICON[index], float(score)
