# ProtocolTrace

A source-bound research workflow agent for detecting omissions and contradictory SOP versions before someone attempts laboratory work. A user describes a parameter or requests a checklist, the agent identifies relevant fields, selects current revisions, retrieves exact source lines, checks for disagreement, and abstains when evidence is missing, conflicting or out of date. It writes a transparent trace of the steps. Nothing is executed or changed on the user's behalf.

## Run immediately

Requires Python 3.11+; the core agent and local demo use only the standard library.

```sh
python -m unittest discover -v
python protocoltrace.py "audit missing parameters" fixture-current.txt fixture-superseded.txt fixture-conflicting.txt
python server.py
```

Open http://127.0.0.1:8765 for a local demonstration. The examples are entirely synthetic and are **not** real laboratory procedures.

## Format and boundaries

One named source per file, with a `Status: current`, `Status: superseded` or `Status: draft` line and parameters such as `Temperature: 20 C`. If none are explicitly current, agreeing unspecified sources are labeled provisional. Exact text matches only (whitespace/case normalization). The agent does not interpret arbitrary prose, infer independence, convert units, decide which conflicting value is correct, or establish scientific validity. Users must verify document status and transcribe relevant fields faithfully; missing information is a question for the author, not a reason to improvise.

The deterministic planner, retriever, revision filter and verifier are deliberately inspectable rather than a free-text LLM; this is a constrained agent, not a general AI reasoning system. Each response has a source SHA-256, exact line citations, and a tool trace.

## Future AGI integration

```sh
python -m venv .venv
# Activate the virtual environment, then:
python -m pip install -r requirements-eval.txt
python evaluate_local.py
```

The evaluation suite calls Future AGI's `fi.evals.evaluate()` local `equals` and `is_json` metrics with no paid provider. The cases are hand-designed synthetic regression tests, not externally validated performance evidence. The agent core's own trace is distinct from a hosted Future AGI trace; it doesn't claim hosted tracing or a model-based factuality score.

## Planned submission

Future AGI Hacks, Research and Knowledge Work. AI-assisted original prototype. No real research records, identities, API keys or confidential information. The participant guide requires a public repository and live demonstration; publication and actual contest submission are separate steps.
