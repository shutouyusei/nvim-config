# Neovim config repo

- `ai/AGENTS.md` and `ai/skills/` are not rules for this repo alone: `scripts/sync_ai.sh` links them into `~/.claude` and `~/.gemini`, so an edit takes effect in every project at once.
- Other machines auto-pull `main` and run what they pull. Treat a push to `main` as a deploy, and ask first.
- After a change, run `scripts/check.sh`. It does not start the full config; for plugin or keymap changes, also open Neovim and try them.
