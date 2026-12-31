# Neovim Config

Minimal Neovim **>= 0.13** config using built-in `vim.pack` and `nvim-pack-lock.json` for macOS and Linux.

## Quick Install

```bash
git clone https://github.com/shutouyusei/nvim-config.git ~/.config/nvim
~/.config/nvim/scripts/install.sh --auto-sync
```

Flags: `--auto-sync` (daily lockfile sync), `--skip-nvim`, `--skip-deps`.

For plain terminals or SSH sessions without Nerd Fonts, launch with `NVIM_ASCII=1 nvim`.

## Multi-PC Sync & Updates

- **Auto-sync (secondary PCs)**: Clean repos fast-forward pull on startup (every 24h) or daily via `--auto-sync` and restore plugins from `nvim-pack-lock.json`.
- **Upgrade everything (primary PC)**: Run `~/.config/nvim/scripts/update.sh`, then commit and push `nvim-pack-lock.json`.
- **In-editor commands**: `:ConfigSync`, `:ConfigStatus`, `:PackClean`, `:ConfigDoctor`, `:AiSync`, `:ResearchInit`.

## Keymaps

Leader is `<Space>`.

| Key | Action |
| :--- | :--- |
| `jj` (Insert / Terminal) | Escape to Normal mode |
| `<leader>w` + `hjkl` | Move between windows |
| `<leader><space>` / `<leader>/` | Find files / Live grep |
| `<leader>e` | File explorer |
| `<C-/>` | Toggle bottom terminal (`:Term`) |
| `<leader>ac` / `<leader>as` | Toggle / select AI CLI (Sidekick) |
| `<leader>at` / `<leader>ap` | Send context / AI prompt library |
| `<leader>gg` | Lazygit |
| `<leader>gp` / `<leader>gi` | GitHub Pull Requests / Issues |
| `<leader>gv` / `<leader>gl` | CodeDiff / History |
| `<leader>xx` / `<leader>xX` | Diagnostics (Trouble) |
| `<leader>ft` / `<leader>xt` | Find TODOs / Todo list (Trouble) |
| `]t` / `[t` | Next / Previous TODO comment |
| `gd` / `gr` / `K` | Definition / References / Hover |
| `<leader>cs` / `<leader>cS` | Document symbols / Outline |
| `<leader>ca` / `<leader>cr` / `<leader>cf` | Code action / Rename / Format |
| `<leader>ch` | Switch C/C++ source & header |
| `<leader>cp` / `<leader>cP` | PDF preview (hot reload) / Stop preview |

## Markdown Viewer

[markview.nvim](https://github.com/OXY2DEV/markview.nvim) renders Markdown in the buffer and shows LaTeX as Unicode symbols. Insert mode shows the raw source; `:Markview toggle` turns rendering off.

## Remote PDF Preview (Sioyek + SSH)

- **Mac setup**: Sioyek is installed at `/Applications/sioyek.app` (from upstream GitHub Releases; approve once in **System Settings > Privacy & Security** on first open) and the local HTTP bridge runs as a LaunchAgent (`~/.config/nvim/scripts/pdf_bridge_server.py --install-launchd`).
- **SSH tunnel**: Add `RemoteForward` to `~/.ssh/config` for any remote host where you run `nvim` (including Neovim 0.13 `:connect ssh://`):

```sshconfig
Host your-remote-host
  RemoteForward 127.0.0.1:8766 127.0.0.1:8766
```

- **Usage**: Open a `.tex`, `.typ`, `.rmd`, `.qmd`, or `.md` buffer and press `<leader>cp` (or `:PdfPreview [file]`), or open any `.pdf` directly from the file explorer (`<leader>e`) / picker (`<leader><space>`) to launch Sioyek / SSH preview automatically without loading binary PDF text into Neovim. Locally this opens Sioyek directly; over SSH it watches the PDF directory and pushes updates over the tunnel so Sioyek reloads silently in-place without stealing focus.

## AI Research Harness (Local Git + Karpathy `autoresearch`)

Shared rules and skills live in `ai/` and sync across all PCs alongside this repo:

- `ai/AGENTS.md`: operating rules shared by Claude Code, Antigravity (`agy`), and Gemini CLI.
- `ai/skills/`: `survey` (primary-source lit survey), `autoresearch` (local-Git ratchet loop), `review` (cross-model adversarial review & evidence audit).
- `ai/rules/`: rules for one machine only, not linked by `sync_ai.sh`. `gpu-queue.md` (GPU jobs through `jb add`): link it with `ln -s ~/.config/nvim/ai/rules/gpu-queue.md ~/.claude/rules/`.
- `ai/templates/`: `AGENTS.md`, `program.md`, `results.tsv`, `memory.md` (shared project memory).
- `ai/statusline/`: unified Claude Code & Antigravity (`agy`) 4-row Research Dashboard (`statusline.sh` + `render.py` + `visuals.py`, with mode pills, high-contrast context/quota bars, autoresearch badge, and an AI-colored Truecolor Token Campfire). Linked to `~/.claude/statusline-command.sh` and `~/.gemini/statusline.sh` (in `agy`, run `/statusline ~/.gemini/statusline.sh` once to enable).
- **Sync links**: `scripts/sync_ai.sh` (also run automatically by `install.sh`, `update.sh`, `:ConfigSync`, and `:AiSync`) symlinks `AGENTS.md`, each skill, and the status line into `~/.claude/` and `~/.gemini/` while backing up any conflicting existing files.
- **New research project**: Run `:ResearchInit [dir]` in Neovim to copy templates (including `docs/memory.md`), link `CLAUDE.md -> AGENTS.md`, and add `results.tsv` and `run.log` to `.gitignore` so `git reset` never erases experiment logs.
