# KAIS NEXUS

**V3.0 RC1 — an offline, evidence-first workflow orchestration prototype.**
[العربية](README_AR.md) · [Operating doctrine](DOCTRINE_2027.md) · [Contributing](CONTRIBUTING.md)

KAIS NEXUS demonstrates accountable decision-support workflows with eight deterministic specialist roles, structured inputs, transparent routing, explicit review gates, correction records and a bilingual English/Arabic dashboard.

The initial example domain is maritime operations, but the architecture illustrates reusable patterns for evidence-driven workflows, including deduplication, separating completed from open wait times, and distinguishing drafts from approvals.

## Quick start

Requires Python 3.10 or newer; no third-party dependencies or API key.

```sh
python -m unittest discover -v
python server.py
```

Open the printed loopback URL in your browser. Try the eight synthetic scenarios, inspect the routing and review results, record a sample correction, or enter manually verified KAPI scores. Stop the application with Ctrl+C. Windows launch scripts are provided, but not verified on Windows in this release.

Run a single scenario:
```sh
python nexus.py waiting --db demo.db
```

## Architecture

| Component | Purpose |
|---|---|
| nexus.py | Schema validation, routing, deterministic reviews, SQLite event store |
| legacy_nexus.py | Original rule engine and KAPI calculations |
| sdk_adapter.py | Optional agent-definition factory; no live SDK execution |
| server.py | Loopback-only HTTP service |
| dashboard.html, app.js, style.css | Bilingual dashboard |
| test_baseline.py, test_p02.py | Unit, regression, and HTTP security tests |

## Status and scope

This is an early public prototype, not a mature production system. The eight roles are deterministic rule handlers, not eight independently running LLM agents. The SDK adapter has a mock-tested factory only; live model calls remain disabled. Review checks are not external audits, regulatory compliance, or authorization. SQLite data is unencrypted; use synthetic data only. No institutional affiliation is implied. Never expose the server publicly.

## Roadmap

- Improve test coverage, contributor onboarding and cross-platform verification.
- Explore configurable workflows and independent evaluation.
- Validate an opt-in SDK adapter in a separate release with explicit security and cost controls.
- Document real-world feedback as it is voluntarily contributed; no adoption is claimed yet.

MIT-licensed. Contributions and reproducible bug reports are welcome.

## Engineering Division (V3.0 RC1)
The eight domain roles remain intact; seven new scripted engineering roles model planning, specification, red/green checks, root-cause tracing, bounded review, fresh verification and lesson proposals. Run `python engineering.py` or the dashboard demos. V2.1 hybrid routing is preserved with 30 FCC contract-mock cases, never live FCC. The new engineering review parses illustrative snippets only, not an exhaustive diff or independent security audit. Planned parallel batches execute sequentially in the demo. Human approval remains separate. See [engineering review and upstream references](ENGINEERING_REVIEW.md).

## Optional V3.1 local model pilot
See [LOCAL_AGENTS.md](LOCAL_AGENTS.md) for the separate CLI-only opt-in. The core remains offline by default. Real local inference was exercised; see [the pilot report](LOCAL_MODEL_TEST.md). It is advisory, not production-approved.
