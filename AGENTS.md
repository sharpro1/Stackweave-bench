# Project model API

- Model-backed dataset construction and validation use the shared project API in `.env.local`.
- For Python, use `client.model_config.load_model_config`; for other commands, use `python3 scripts/with_api.py -- COMMAND ...`.
- Codex uses the OpenAI endpoint ending in `/v1`. Claude Code uses the Anthropic root endpoint: `load_model_config(provider='anthropic')` or `python3 scripts/with_api.py --provider anthropic -- claude ...`. Reuse the shared key unless the user provides an explicit provider override.
- Launch model-backed Harbor trials with `python3 scripts/run_harbor.py ...` so they use the same gateway and credentials.
- Do not duplicate the key in source, task data, command arguments, logs, Docker build arguments, or images. Preserve `.env.local` as an ignored private file with mode `0600`.
- Read `docs/MODEL-API.md` for configuration precedence and execution examples. Existing shell overrides are intentional and take precedence over the local file.
