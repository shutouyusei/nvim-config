# Neovim Config

Minimal Neovim **>= 0.13** config using built-in `vim.pack` and `nvim-pack-lock.json` for macOS and Linux.

## Quick Install

```bash
git clone https://github.com/shutouyusei/NvimLazy.git ~/.config/nvim
~/.config/nvim/scripts/install.sh --auto-sync
```

Flags: `--auto-sync` (daily lockfile sync), `--with-wezterm`, `--skip-nvim`, `--skip-deps`.

For plain terminals or SSH sessions without Nerd Fonts, launch with `NVIM_ASCII=1 nvim`.

## Multi-PC Sync & Updates

- **Auto-sync (secondary PCs)**: Clean repos fast-forward pull on startup (every 24h) or daily via `--auto-sync` and restore plugins from `nvim-pack-lock.json`.
- **Upgrade everything (primary PC)**: Run `~/.config/nvim/scripts/update.sh`, then commit and push `nvim-pack-lock.json`.
- **In-editor commands**: `:ConfigSync`, `:ConfigStatus`, `:PackClean`, `:ConfigDoctor`.

## Keymaps

Leader is `<Space>`.

| Key | Action |
| :--- | :--- |
| `jj` (Insert / Terminal) | Escape to Normal mode |
| `<leader><space>` / `<leader>/` | Find files / Live grep |
| `<leader>e` | File explorer |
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
