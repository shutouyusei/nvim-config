local has_nerd_font = vim.g.have_nerd_font ~= false

require("mini.icons").setup({
	style = has_nerd_font and "glyph" or "ascii",
})
MiniIcons.mock_nvim_web_devicons()

require("catppuccin").setup({
	flavour = "auto",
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

local lualine_opts = {
	theme = "catppuccin-nvim",
	globalstatus = true,
	icons_enabled = has_nerd_font,
}
if not has_nerd_font then
	lualine_opts.component_separators = { left = "|", right = "|" }
	lualine_opts.section_separators = { left = "", right = "" }
end
require("lualine").setup({
	options = lualine_opts,
	tabline = {
		lualine_a = {
			{
				"buffers",
				max_length = function()
					return math.floor(vim.o.columns * 0.9)
				end,
				show_filename_only = true,
				hide_filename_extension = false,
				show_modified_status = true,
				mode = 0,
				filetype_names = {
					snacks_dashboard = "Dashboard",
					snacks_picker_list = "Explorer",
					sidekick_terminal = "AI",
					trouble = "Trouble",
				},
				symbols = has_nerd_font and {
					modified = " ●",
					alternate_file = "",
					directory = "",
				} or {
					modified = " *",
					alternate_file = "",
					directory = "/",
				},
			},
		},
		lualine_z = {
			{
				"tabs",
				cond = function()
					return #vim.api.nvim_list_tabpages() > 1
				end,
			},
		},
	},
})

local wk = require("which-key")
wk.setup({
	preset = "modern",
})
wk.add({
	{ "<leader>a", group = "AI" },
	{ "<leader>b", group = "Buffer" },
	{ "<leader>c", group = "Code" },
	{ "<leader>f", group = "Find" },
	{ "<leader>g", group = "Git" },
	{ "<leader>gh", group = "Git Hunks" },
	{ "<leader>u", group = "UI / Toggle" },
	{ "<leader>w", proxy = "<c-w>", group = "Windows" },
	{ "<leader>x", group = "Diagnostics" },
})

local function setup_hlchunk()
	local is_dark = vim.o.background == "dark"
	local chunk_conf = {
		enable = true,
		style = "#00aaff",
	}
	if not has_nerd_font then
		chunk_conf.chars = {
			left_arrow = "-",
			horizontal_line = "-",
			vertical_line = "|",
			left_top = "+",
			left_bottom = "+",
			right_arrow = ">",
		}
	end

	require("hlchunk").setup({
		chunk = chunk_conf,
		line_num = {
			enable = true,
			style = "#ff007c",
		},
		blank = {
			enable = vim.o.termguicolors,
			chars = { " " },
			style = is_dark and {
				{ bg = "#2a273f" },
				{ bg = "#232d2b" },
				{ bg = "#2d2638" },
				{ bg = "#212c38" },
			} or {
				{ bg = "#fff0f5" },
				{ bg = "#f0fff0" },
				{ bg = "#e6e6fa" },
				{ bg = "#e0ffff" },
			},
		},
	})
end

setup_hlchunk()
vim.api.nvim_create_autocmd("OptionSet", {
	group = vim.api.nvim_create_augroup("UserHlchunkTheme", { clear = true }),
	pattern = "background",
	callback = setup_hlchunk,
})
