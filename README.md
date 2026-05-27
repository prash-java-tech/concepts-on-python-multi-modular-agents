# Multi-Modular Math Agents (FastAPI + NLP Intent Routing)

A small but production-shaped Python service that takes a **natural-language
prompt** plus a **list of numbers** and dispatches the work to one of five
specialised math agents:

| Agent                   | Operation       | Example prompt                |
| ----------------------- | --------------- | ----------------------------- |
| `AdditionAgent`         | `add`           | *"please add these numbers"*  |
| `SubtractionAgent`      | `subtract`      | *"subtract the second one"*   |
| `MultiplicationAgent`   | `multiply`      | *"what's the product?"*       |
| `DivisionAgent`         | `divide`        | *"divide a by b"*             |
| `ModuloAgent`           | `modulo`        | *"give me the remainder"*     |

The HTTP layer is **FastAPI**, the orchestration layer is a custom
**router agent**, and the AI layer is a **rule-based + fuzzy NLP intent
classifier** built on top of `rapidfuzz`.

---

## 1. Architecture at a glance

```
                  ┌──────────────────────────┐
   HTTP request ──▶│  FastAPI  (app/main.py)  │
                  └────────────┬─────────────┘
                               │ Pydantic-validated payload
                               ▼
                  ┌──────────────────────────┐
                  │  AgentRouter             │  app/agents/router.py
                  │  ──────────────────────  │
                  │  1. classify prompt      │──┐
                  │  2. look up agent        │  │
                  │  3. call agent.run(nums) │  │
                  └────────────┬─────────────┘  │
                               │                 │
                               ▼                 ▼
                  ┌──────────────────────────┐  ┌──────────────────────┐
                  │  MathAgent subclasses    │  │  IntentClassifier    │
                  │  add / sub / mul / div / │  │  app/nlp/...py       │
                  │  mod                     │  │                      │
                  └──────────────────────────┘  │  • symbol scan       │
                                                │  • keyword scan      │
                                                │  • fuzzy fallback    │
                                                │    (rapidfuzz)       │
                                                └──────────────────────┘
```

Each box has one responsibility, so adding a new operation later (e.g.
`power`) is just:

1. Create `app/agents/power.py` extending `MathAgent`.
2. Add a `POWER` value to the `Operation` enum.
3. Add synonyms to the lexicon in `intent_classifier.py`.
4. Register the agent in `AgentRouter.__init__`.

Nothing in the FastAPI layer needs to change.

---

## 2. Project layout

```
concepts-on-python-multi-modular-agents/
├── README.md                ← you are here
├── requirements.txt         ← pinned runtime dependencies
├── .gitignore
└── app/
    ├── __init__.py          ← package version
    ├── main.py              ← FastAPI app + endpoints
    ├── schemas.py           ← Pydantic request / response models
    ├── agents/
    │   ├── __init__.py      ← re-exports
    │   ├── base.py          ← abstract MathAgent + AgentResult
    │   ├── addition.py
    │   ├── subtraction.py
    │   ├── multiplication.py
    │   ├── division.py      ← rejects /0
    │   ├── modulo.py        ← rejects %0
    │   └── router.py        ← AgentRouter, UnknownIntentError
    └── nlp/
        ├── __init__.py
        └── intent_classifier.py   ← rule-based + fuzzy classifier
```

---

## 3. The AI / NLP layer in detail

The intent classifier is intentionally **lightweight, deterministic and
offline** so the service runs without LLM credentials. It runs three
stages, in order, and stops at the first one that produces a match:

1. **Symbol scan** — if the prompt contains `+`, `*`, `/`, `%` (or a
   stand-alone `x`) the operation is unambiguous. Confidence `0.99`.
2. **Keyword scan** — search the prompt for any synonym from the
   curated lexicon (`"add"`, `"plus"`, `"sum"`, `"minus"`,
   `"divided by"`, `"remainder"`, …). Multi-word terms win over
   shorter ones. Confidence `0.95`.
3. **Fuzzy fallback** — `rapidfuzz.process.extractOne` with
   `partial_ratio` finds the closest synonym for typos like
   *"substract"* or *"multipl"*. Accepted only above score `75/100`.
   Confidence is capped at `0.94` so it never beats an exact keyword.

If all three stages fail, the API returns **HTTP 422** with a hint
listing the supported keywords.

> **Why not an LLM by default?** For a tightly-scoped domain like
> arithmetic, a 50-line rule + fuzzy classifier matches an LLM in
> accuracy, runs in microseconds, costs nothing, and never hallucinates.
> The `IntentClassifier` is exposed via a single `classify(prompt)`
> method, so swapping it for an LLM-backed implementation later is a
> drop-in change.

---

## 4. API reference

### `GET /`
Service banner + version + list of endpoints.

### `GET /health`
Liveness probe. Returns `{"status": "ok"}`.

### `GET /operations`
Returns the operations this deployment can dispatch to.

### `POST /calculate`
The main endpoint.

**Request body**

```json
{
  "prompt": "please add these numbers",
  "numbers": [10, 5, 2]
}
```

**Response body**

```json
{
  "operation": "add",
  "agent": "AdditionAgent",
  "inputs": [10, 5, 2],
  "result": 17,
  "explanation": "10 + 5 + 2 = 17",
  "confidence": 0.95
}
```

**Error responses**

| Status | Cause                                           |
| ------ | ----------------------------------------------- |
| `400`  | Agent rejected the inputs (e.g. divide by zero) |
| `422`  | Prompt did not match any known operation, or payload failed Pydantic validation |

---

## 5. Running it locally

### 5.1 Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 5.2 Start the server

```bash
uvicorn app.main:app --reload
```

The interactive Swagger UI is then served at
<http://127.0.0.1:8000/docs>.

### 5.3 Try it

```bash
# addition
curl -s -X POST http://127.0.0.1:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"add these","numbers":[10,5,2]}'

# division (handles "divided by" multi-word synonym)
curl -s -X POST http://127.0.0.1:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"divided by","numbers":[20,4]}'

# modulo by symbol
curl -s -X POST http://127.0.0.1:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"a % b please","numbers":[17,5]}'

# typo tolerance via fuzzy fallback
curl -s -X POST http://127.0.0.1:8000/calculate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"substract them","numbers":[10,3]}'
```

---

## 6. Extending the system

Adding a new agent (say, `power`) takes four small edits:

1. `app/schemas.py` — add `POWER = "power"` to the `Operation` enum.
2. `app/agents/power.py` — create a `PowerAgent(MathAgent)` with
   `operation = Operation.POWER`, `symbol = "^"`, and a `_compute`
   that runs `reduce(pow, numbers)`.
3. `app/nlp/intent_classifier.py` — add synonyms (`"power"`, `"raised to"`,
   `"^"`) to the lexicon / symbol map.
4. `app/agents/router.py` — append `PowerAgent()` to the default agent
   list.

The FastAPI layer needs **zero** changes.

---

## 7. Design notes

* **Stateless agents.** Every agent is a small pure-function class.
  This keeps them trivially thread-safe and easy to test.
* **`functools.reduce` for left-folds.** Subtraction, division and
  modulo are left-associative, and `reduce` expresses that cleanly
  without special-casing 2-vs-N operands.
* **Defensive validation in the base class.** `_validate` enforces
  the `len(numbers) >= 2` rule once, so subclasses only worry about
  their math.
* **Negative-number safety.** The classifier deliberately does **not**
  treat `-` as a subtraction symbol, because a leading `-` could be a
  negative number. We rely on the keyword `"minus"` instead.
* **Dependency injection via FastAPI `Depends`.** The router is
  resolved through a provider, so tests can swap it for a stub.
