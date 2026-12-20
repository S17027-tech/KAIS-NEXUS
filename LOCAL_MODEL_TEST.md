# Real local-model pilot (2026-12-20)

- Runtime: Ollama 0.40.25, official Linux amd64 release archive verified against published SHA-256. CPU-only lab.
- Model: `qwen2.5:1.5b-instruct` (Q4_K_M, 986061892 bytes, Apache-2.0 model listing).
- Manifest digest: `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`.
- Server logs confirmed `Ollama cloud disabled: true` and binding to `127.0.0.1:11434`. Runtime and model were obtained from official distribution sources; no API key or paid inference provider configured. Not a network-isolation or security audit.
- Initial genuine inference returned HTTP 200 with malformed contract (concerns string, unexpected key). Adapter correctly blocked it. Added per-role JSON schema to the request and kept independent strict validation.
- Repeated full synthetic waiting case: 8/8 completed, structurally accepted role calls (port_performance plus seven engineering roles), same local model sequentially. Deterministic baseline: three completed waits of 2, 4 and 6 hours, mean 4 hours; one open wait of 9 hours excluded. Incorrect advice described 2 completed waits and 9 open waits and later agents echoed unsupported claims. Therefore semantic quality failed the pilot; do not promote this model for operational decisions.
- Separate domain-only run across all eight fixtures: 8/8 structurally accepted, for a total of 16 accepted real calls across 15 unique roles. Further semantic errors included labeling both synthetic IDs as duplicates and reversing the IMSAS implementation/legal-change flags. No claim of factual or regulatory correctness.
- No model output executed, no real records, no automatic release, no external tool calls by the client. `release_authorized=false`; deterministic baseline unchanged.
- 110 automated Python tests passed locally after SQLite connection fix and structured-output regression coverage. GitHub CI status is tracked separately in Actions.
- The next step is independent semantic benchmark/grounded verification with a stronger locally licensed model, before any production or broader data access. Model size/license alone is not a safety guarantee.

Reproduce (preinstalled local runtime and verified model required):

```sh
python -m unittest discover -v
python local_agents.py waiting --model qwen2.5:1.5b-instruct --digest 65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b --confirm-local-only
```
