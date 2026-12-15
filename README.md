# Neovim Config

Minimal Neovim **>= 0.13** config using built-in `vim.pack` and `nvim-pack-lock.json` for macOS and Linux.

## Quick Install

```bash
git clone https://github.com/shutouyusei/NvimLazy.git ~/.config/nvim
~/.config/nvim/scripts/install.sh --auto-sync
```

Flags: `--auto-sync` (daily lockfile sync), `--with-wezterm`, `--skip-nvim`, `--skip-deps`.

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
| `<leader>gg` | Lazygit |
| `<leader>gv` / `<leader>gl` | CodeDiff / History |
| `<leader>xx` / `<leader>xX` | Diagnostics (Trouble) |
| `gd` / `gr` / `K` | Definition / References / Hover |
| `<leader>ca` / `<leader>cr` / `<leader>cf` | Code action / Rename / Format |
| `<leader>ch` | Switch C/C++ source & header |
