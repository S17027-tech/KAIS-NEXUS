# Contributor instructions
Keep the project synthetic-only and dependency-free by default. Preserve the eight roles, transparent routing, manual KAPI scores and explicit review boundaries. Do not enable live SDK calls, add secrets or real records, or expose the loopback server. Run `python -m unittest discover -v` before submitting code changes. Do not equate rule checks with independent review or production approval.

## Engineering workflow
- Lead: identify scope, dependencies, allowed paths, acceptance checks and handoff.
- Planner: read relevant code first, record acceptance and unresolved questions.
- Builder: add regression tests, observe failure, make minimal changes and rerun.
- Debugger: reproduce, isolate cause, verify correction; avoid speculative fixes.
- Reviewer: examine functional regressions, boundaries/security, and change impact; identify evidence and limits.
- Shipper: execute fresh checks; report actual results, prepare a PR; do not auto-merge or approve production.
- Memory: propose a short verified correction; preserve human approval before persistent rules.
No third-party skill code installed or executed. No external provider, secrets, private records or new permissions.
