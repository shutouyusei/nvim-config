# Markdown Viewer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans.

**Goal:** Rendered Markdown in the buffer, LaTeX commands shown as Unicode symbols.
**Architecture:** markview.nvim added through vim.pack, configured in one new module.
**Tech Stack:** Neovim 0.13, markview.nvim ^29, existing latex/markdown parsers, mini.icons.
**Spec:** docs/superpowers/specs/2026-12-24-markdown-viewer-design.md

## Global Constraints
- No images, no external converter.
- No commit until the user has checked the sample on screen.

## Review Focus
Wide tables, fractions, matrices, unsupported sub/superscript letters, insert-mode switching: all in the sample file, checked by eye.

### Task 1: markview.nvim
**Files:** modify lua/plugins/pack.lua, init.lua, README.md, nvim-pack-lock.json (generated); create lua/plugins/markdown.lua
- [ ] Add markview.nvim to vim.pack.add with version range ^29
- [ ] markdown.lua: filetypes markdown/quarto/rmd, mini icons, default modes (raw in insert), wrap + linebreak, spell off in those filetypes
- [ ] require("plugins.markdown") after plugins.treesitter
- [ ] Headless check on a sample: preview extmarks contain σ, α, ∑
- [ ] Run scripts/check.sh (expected: no FAIL lines)
- [ ] User checks the sample on screen
