# V3.0 RC1 — upstream assessment and verification

Reviewed public upstream documentation and license texts on 2026-12-20. This is a source-document assessment, not a complete repository or dependency audit.

| Upstream | License observed | Workflow mapped to KAIS NEXUS | Decision |
|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | [MIT](https://github.com/obra/superpowers/blob/main/LICENSE) | plan decomposition, brainstorming, TDD, root-cause debugging, fresh verification | independently implemented workflow; no install |
| [getsentry/skills](https://github.com/getsentry/skills) | [Apache-2.0](https://github.com/getsentry/skills/blob/main/LICENSE) | bug/security review, PR preparation and CI iteration | local checks and contributor guidance; CLI and external service actions not invoked |
| [trailofbits/skills](https://github.com/trailofbits/skills) | [CC BY-SA 4.0](https://github.com/trailofbits/skills/blob/main/LICENSE) | [differential review](https://github.com/trailofbits/skills/blob/main/plugins/differential-review/README.md), scoped impact | local AST direct-caller demonstration; no upstream text/code redistributed |

No upstream skill package, shell script, CLI dependency or executable was installed or invoked, and no upstream files were copied. All V3 implementation is original and MIT licensed. External model/runtime costs and telemetry vary; not verified. Pinning revisions, inspecting full sources/dependencies, and verifying a sandboxed installation remain prerequisites for real skill installation.

## Verified local behavior
- 79 pre-existing tests passed on the V2.1 baseline.
- 93 tests passed after V3 changes (14 new engineering checks included).
- Two fixed demos exercise red/green regression outputs, cause tracing, three narrow review categories, fresh verification, and a proposed correction.
- Hybrid mock suite retains its 30 fixed fixtures; no provider is contacted.
- API route is local, uses existing Host/Origin/token guards; only fixed demo IDs accepted. Separate SQLite file.
- No changes to the eight domain definitions, KAPI weights or locked live-model path. No runtime cost for this local test.
- JavaScript syntax check passed. Visual browser, actual Windows execution, complete upstream audit, independent LLM orchestration, and external security certification are not established.

## Release gates and rollback
Testing supports a synthetic RC only. A review over a sample snippet is not review of all source code. Human review is mandatory; no automatically approved merge. Keep public release on a separate branch and retain prior main. Stop on failed tests, secret or non-synthetic input, unexpected permissions or external calls; revert branch changes or use main. KAPI total is not issued: impact and time-saving baselines are unmeasured.
