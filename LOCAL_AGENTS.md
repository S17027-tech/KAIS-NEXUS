# V3.1 local-agent pilot — RC1

V3.0's 15 role definitions remain available. This optional CLI adds actual language-model requests through an existing Ollama instance: each request has its own role prompt, fixed synthetic case and bounded prior advisory summaries. The eight domain roles can be selected by case; the seven engineering roles follow in sequence. This is not eight simultaneous agents, independent models, automatic code editing or a full SDK integration.

## Preconditions
- Install a trusted local Ollama runtime and a reviewed model yourself in a separate environment, only if the model license/hardware/storage requirements are suitable. This repository does not install or pull anything and supplies no model weights.
- Confirm Ollama is running locally on 127.0.0.1:11434 and has cloud features disabled, e.g. start the service with OLLAMA_NO_CLOUD=1 and verify the server log states cloud is disabled. See https://docs.ollama.com/faq. A localhost URL alone is not proof a server cannot use cloud features; the client cannot attest server settings. Use disconnected networking for high-assurance testing. Do not use private records.
- Determine the installed model's exact tagged name and full SHA-256 digest from the local model list. Select a local model not using a cloud or remote tag. Do not use mutable latest tags. The client checks the digest, positive size and rejects reported remote metadata before the call sequence. A trusted local server and unchanged model tag are prerequisites.
- Run tests first with Python 3.10+; no pip dependency.

## CLI
After the above checks, use your exact model and full digest (placeholders below):
```
python local_agents.py waiting --model YOUR_MODEL:TAG --digest YOUR_64_HEX_DIGEST --confirm-local-only
```
Use `--domain-only` for a single role. The default calls the selected domain role and seven engineering roles, sequentially. No free-form prompts or file access. No HTTP dashboard route activates real models. This never executes model-proposed tools/commands or makes a release decision. Model output is untrusted advisory data; the deterministic result remains the baseline.

## Limits and tests
- Direct HTTP to fixed IPv4 loopback only, no remote hostname, proxy, redirect following, credentials or model pulling.
- Only /api/tags and /api/chat are allowed. Request/response byte bounds, 192 requested output tokens per call, limited context, socket timeout and best-effort session deadline. Invalid outputs or a failed check stop the sequence; no automatic fallback to paid models.
- Actual local inference was exercised with Ollama 0.40.25 and the pinned Qwen2.5 1.5B Instruct model. See [the pilot report](LOCAL_MODEL_TEST.md). Strict JSON schema and independent client validation are applied; accepted structure does not imply correct advice.
- Zero API fees for simulator testing; a real local run uses the operator's hardware/electricity. No paid provider or costs are configured.
- See official API documentation: https://docs.ollama.com/quickstart and https://docs.ollama.com/api/chat .
- Preserve V3.0 branch and main. Roll back by not invoking the optional module and using V3.0. No database migration, secrets, state persistence or installed skills changes.
