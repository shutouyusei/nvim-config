-- Register PackChanged hook BEFORE vim.pack.add() so initial installs trigger it too.
vim.api.nvim_create_autocmd("PackChanged", {
	callback = function(ev)
		local name = ev.data.spec.name
		local kind = ev.data.kind
		if name == "nvim-treesitter" and (kind == "install" or kind == "update") then
			if not ev.data.active then
				vim.cmd.packadd("nvim-treesitter")
			end
			pcall(vim.cmd, "TSUpdate")
		end
	end,
})

vim.pack.add({
	-- UI & theme
	{ src = "https://github.com/catppuccin/nvim", name = "catppuccin" },
	"https://github.com/echasnovski/mini.icons",
	"https://github.com/nvim-lualine/lualine.nvim",
	"https://github.com/folke/which-key.nvim",
	"https://github.com/shellRaining/hlchunk.nvim",
	"https://github.com/folke/snacks.nvim",

	-- Completion & snippets (version range downloads prebuilt Rust fuzzy binary)
	{ src = "https://github.com/Saghen/blink.cmp", version = vim.version.range("^1") },
	"https://github.com/rafamadriz/friendly-snippets",

	-- LSP, Mason & formatting
	"https://github.com/mason-org/mason.nvim",
	"https://github.com/mason-org/mason-lspconfig.nvim",
	"https://github.com/neovim/nvim-lspconfig",
	"https://github.com/p00f/clangd_extensions.nvim",
	"https://github.com/stevearc/conform.nvim",

	-- Treesitter
	{ src = "https://github.com/nvim-treesitter/nvim-treesitter", version = "main" },

	-- Markdown rendering (LaTeX shown as Unicode)
	{ src = "https://github.com/OXY2DEV/markview.nvim", version = vim.version.range("^29") },

	-- Git & diagnostics
	"https://github.com/lewis6991/gitsigns.nvim",
	"https://github.com/MunifTanjim/nui.nvim",
	"https://github.com/esmuellert/codediff.nvim",
	"https://github.com/folke/trouble.nvim",
	"https://github.com/folke/todo-comments.nvim",

	-- AI
	"https://github.com/folke/sidekick.nvim",

	-- Lean 4
	"https://github.com/nvim-lua/plenary.nvim",
	"https://github.com/Julian/lean.nvim",
}, { confirm = false })
