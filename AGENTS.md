# Agent instructions: guarded-agent

A small open-source version of the operations assistant's safety design (wedocompute-com `backend/ops/`): tools at
three trust levels, an approval queue, fenced untrusted text, and a prompt-injection eval. Part of Eire Ford's job
search; the hub one folder up has the shared rules (`../AGENTS.md`, `../docs/`).

- `pytest`: unit tests with a scripted model; no network. Run before every pull request.
- `pytest evals -m eval`: the real model (Claude Opus 5.5), a few cents a run. Run when the loop, the prompt, the
  tools or the model change.
- Keep it small and dependency-light (only `anthropic`). Nothing here may name real clients or use real data.
