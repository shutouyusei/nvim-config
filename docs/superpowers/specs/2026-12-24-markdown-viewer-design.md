# Markdown viewer: design

## Intent
Read Markdown inside Neovim, in the terminal (WezTerm), with formulas readable as symbols.

## Goals / non-goals / anti-goals
- Goals: rendered Markdown in the buffer; LaTeX commands shown as Unicode symbols.
- Non-goals: images of formulas, browser preview, changing terminal.
- Anti-goals: visual glitches. Zero glitches cannot be promised.

## Constraints
Neovim 0.13 with vim.pack; macOS and Linux; other machines auto-pull main.

## Approaches
1. markview.nvim (chosen): built-in LaTeX-to-Unicode, no external converter. Math layout is mostly on one line.
2. render-markdown.nvim + utftex: stacked fractions and limits, but utftex is not in Homebrew and adds virtual lines.
3. Image rendering (snacks.image) or browser preview: rejected, the user wants no images and chose in-buffer.

## Decided
- Add markview.nvim in lua/plugins/pack.lua; settings in lua/plugins/markdown.lua.
- Rendered in normal mode, raw source where editing.
- wrap + linebreak and no spell check in Markdown buffers (changed from nowrap: long prose ran off screen). Tables wider than the window stay unrendered.
- A sample file (Greek letters, fractions, matrices, sub/superscripts, wide tables) checked on screen by the user before any commit.

## Left to the builder
Highlight and padding details; location of the sample file.
