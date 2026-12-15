require("mini.icons").setup()
MiniIcons.mock_nvim_web_devicons()

require("catppuccin").setup({
	flavour = "latte",
	background = {
		light = "latte",
		dark = "mocha",
	},
	transparent_background = true,
	styles = {
		comments = { "italic" },
		keywords = { "italic" },
		functions = { "bold" },
		variables = {},
	},
})
vim.cmd.colorscheme("catppuccin")

require("lualine").setup({
	options = {
		theme = "catppuccin",
		globalstatus = true,
	},
})

local wk = require("which-key")
wk.setup({
	preset = "modern",
})
wk.add({
	{ "<leader>b", group = "Buffer" },
	{ "<leader>c", group = "Code" },
	{ "<leader>f", group = "Find" },
	{ "<leader>g", group = "Git" },
	{ "<leader>gh", group = "Git Hunks" },
	{ "<leader>u", group = "UI / Toggle" },
	{ "<leader>x", group = "Diagnostics" },
})

require("hlchunk").setup({
	chunk = {
		enable = true,
		style = "#00aaff",
	},
	line_num = {
		enable = true,
		style = "#ff007c",
	},
	blank = {
		enable = true,
		chars = { " " },
		style = {
			{ bg = "#fff0f5" },
			{ bg = "#f0fff0" },
			{ bg = "#e6e6fa" },
			{ bg = "#e0ffff" },
		},
	},
})
