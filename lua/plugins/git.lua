require("gitsigns").setup({
	on_attach = function(bufnr)
		local gs = package.loaded.gitsigns
		local function map(mode, lhs, rhs, desc)
			vim.keymap.set(mode, lhs, rhs, { buffer = bufnr, desc = desc })
		end

		map("n", "]h", function()
			if vim.wo.diff then
				vim.cmd.normal({ "]c", bang = true })
			else
				gs.nav_hunk("next")
			end
		end, "Next hunk")
		map("n", "[h", function()
			if vim.wo.diff then
				vim.cmd.normal({ "[c", bang = true })
			else
				gs.nav_hunk("prev")
			end
		end, "Previous hunk")

		map("n", "<leader>ghs", gs.stage_hunk, "Stage hunk")
		map("n", "<leader>ghr", gs.reset_hunk, "Reset hunk")
		map("n", "<leader>ghp", gs.preview_hunk_inline, "Preview hunk inline")
		map("n", "<leader>ghb", function()
			gs.blame_line({ full = true })
		end, "Blame line")
	end,
})

require("codediff").setup(vim.g.have_nerd_font ~= false and {} or {
	explorer = {
		icons = {
			folder_closed = "+",
			folder_open = "-",
		},
	},
})

vim.keymap.set("n", "<leader>gv", "<cmd>CodeDiff<cr>", { desc = "CodeDiff (working tree)" })
vim.keymap.set("n", "<leader>gl", "<cmd>CodeDiff history<cr>", { desc = "CodeDiff history" })
