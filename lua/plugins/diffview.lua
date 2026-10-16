return {
	{
		"dlyongemallo/diffview.nvim",
		cmd = { "DiffviewOpen", "DiffviewToggle", "DiffviewFileHistory", "DiffviewClose" },
		keys = {
			{ "<leader>gv", "<cmd>DiffviewToggle<cr>", desc = "Diff View (working tree, toggle)" },
			{
				"<leader>gl",
				function()
					if require("diffview.lib").get_current_view() then
						require("diffview").close()
					else
						vim.cmd("DiffviewFileHistory")
					end
				end,
				desc = "File History (toggle)",
			},
			{
				"<leader>gl",
				"<esc><cmd>'<,'>DiffviewFileHistory<cr>",
				mode = "v",
				desc = "File History (selection)",
			},
		},
		opts = {},
	},
	{
		-- snacks.scroll animates only the current window, so scrollbind'ed diff
		-- windows fall out of sync; skip the animation in diff mode.
		"snacks.nvim",
		opts = {
			scroll = {
				filter = function(buf)
					for _, win in ipairs(vim.fn.win_findbuf(buf)) do
						if vim.wo[win].diff then
							return false
						end
					end
					return vim.g.snacks_scroll ~= false
						and vim.b[buf].snacks_scroll ~= false
						and vim.bo[buf].buftype ~= "terminal"
				end,
			},
		},
	},
}
