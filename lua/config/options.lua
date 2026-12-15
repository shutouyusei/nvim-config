-- Leader keys must be set before plugins load
vim.g.mapleader = " "
vim.g.maplocalleader = "\\"

-- Encoding
vim.opt.encoding = "utf-8"
vim.scriptencoding = "utf-8"
vim.opt.fileencoding = "utf-8"
vim.opt.fileencodings = "ucs-bom,utf-8,euc-jp,cp932"

-- Indentation & display
vim.opt.shiftwidth = 4
vim.opt.tabstop = 4
vim.opt.expandtab = true
vim.opt.ambiwidth = "single"

-- UI & editing ergonomics
vim.opt.number = true
vim.opt.relativenumber = true
vim.opt.termguicolors = true
vim.opt.signcolumn = "yes"
vim.opt.cursorline = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.splitright = true
vim.opt.splitbelow = true
vim.opt.undofile = true
vim.opt.updatetime = 250
vim.opt.timeoutlen = 300
vim.opt.scrolloff = 4
vim.opt.sidescrolloff = 8
vim.opt.clipboard = "unnamedplus"
vim.opt.confirm = true

-- Spelling
vim.opt.spell = true
vim.opt.spelllang = { "en_us", "cjk" }

-- Folding (treesitter foldexpr applied per-buffer when parser exists)
vim.opt.foldlevel = 99
vim.opt.foldlevelstart = 99
vim.opt.foldenable = true

-- Opacity
vim.opt.winblend = 10
vim.opt.pumblend = 10
