local has_nerd_font = vim.g.have_nerd_font ~= false

local opts = has_nerd_font and {}
	or {
		keywords = {
			FIX = { icon = "F" },
			TODO = { icon = "T" },
			HACK = { icon = "H" },
			WARN = { icon = "W" },
			PERF = { icon = "P" },
			NOTE = { icon = "N" },
			TEST = { icon = "t" },
		},
	}

require("todo-comments").setup(opts)

vim.keymap.set("n", "]t", function()
	require("todo-comments").jump_next()
end, { desc = "Next todo comment" })
vim.keymap.set("n", "[t", function()
	require("todo-comments").jump_prev()
end, { desc = "Previous todo comment" })
vim.keymap.set("n", "<leader>ft", function()
	Snacks.picker.todo_comments()
end, { desc = "Find TODOs" })
vim.keymap.set("n", "<leader>fT", function()
	Snacks.picker.todo_comments({ keywords = { "TODO", "FIX", "FIXME" } })
end, { desc = "Find TODO/FIX/FIXME" })
vim.keymap.set("n", "<leader>xt", "<cmd>Trouble todo toggle<cr>", { desc = "Todo (Trouble)" })
vim.keymap.set("n", "<leader>xT", "<cmd>Trouble todo toggle filter = {tag = {TODO,FIX,FIXME}}<cr>", { desc = "Todo/Fix/Fixme (Trouble)" })
