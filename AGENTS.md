# Agent instructions: guarded-agent

A small open-source version of the operations assistant's safety design (wedocompute-com `backend/ops/`): tools at
three trust levels, an approval queue, fenced untrusted text, and a prompt-injection eval. Part of Eire Ford's job
search; the hub one folder up has the shared rules (`../AGENTS.md`, `../docs/`).

- `pytest`: unit tests with a scripted model; no network. Run before every pull request.
- `pytest evals -m eval`: the real model (Claude Opus 5.5), a few cents a run. Run when the loop, the prompt, the
  tools or the model change.
- Keep it small and dependency-light (only `anthropic`). Nothing here may name real clients or use real data.

## Themes

This project shares lessons with the other projects through the theme files in `../hireeire/docs/themes/`. Its themes:
`agent-safety.md` (agent safety), `ai-evaluation.md` (AI evaluation), `identity-security.md` (identity and security).
Read them before you start. If the work teaches something another project could use, add one dated line to that theme's
lessons.
