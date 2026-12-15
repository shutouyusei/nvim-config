require("sidekick").setup({
	nes = { enabled = false },
	cli = {
		tools = {
			agy = { cmd = { "agy" } },
			claude = { cmd = { "claude" } },
			claude_agents = { cmd = { "claude", "agents" } },
		},
	},
})

local cli = require("sidekick.cli")

vim.keymap.set({ "n", "t" }, "<leader>ac", function()
	cli.toggle()
end, { desc = "Toggle AI CLI" })
vim.keymap.set({ "n", "t" }, "<leader>aa", function()
	cli.toggle()
end, { desc = "Toggle AI CLI" })
vim.keymap.set("n", "<leader>as", function()
	cli.select({ filter = { installed = true } })
end, { desc = "Select AI CLI tool" })
vim.keymap.set("n", "<leader>ad", function()
	cli.close()
end, { desc = "Detach/close AI CLI" })
vim.keymap.set({ "n", "x" }, "<leader>at", function()
	cli.send({ msg = "{this}" })
end, { desc = "Send cursor/selection to AI" })
vim.keymap.set("n", "<leader>af", function()
	cli.send({ msg = "{file}" })
end, { desc = "Send file to AI" })
vim.keymap.set("x", "<leader>av", function()
	cli.send({ msg = "{selection}" })
end, { desc = "Send visual selection to AI" })
vim.keymap.set({ "n", "x" }, "<leader>ap", function()
	cli.prompt()
end, { desc = "AI prompt library" })
vim.keymap.set({ "n", "t", "i", "x" }, "<C-.>", function()
	cli.focus()
end, { desc = "Focus AI CLI" })

vim.api.nvim_create_autocmd("ExitPre", {
	group = vim.api.nvim_create_augroup("UserSidekickExit", { clear = true }),
	callback = function()
		local terminal = package.loaded["sidekick.cli.terminal"]
		if not terminal then
			return
		end
		local jobs = {}
		for _, term in ipairs(terminal.sessions()) do
			if term:is_running() then
				pcall(vim.fn.jobstop, term.job)
				table.insert(jobs, term.job)
			end
		end
		if #jobs > 0 then
			pcall(vim.fn.jobwait, jobs, 500)
		end
	end,
})
