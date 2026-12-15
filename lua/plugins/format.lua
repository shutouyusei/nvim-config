local conform = require("conform")

conform.setup({
	formatters_by_ft = {
		lua = { "stylua" },
		c = { "clang-format" },
		cpp = { "clang-format" },
		python = { "ruff_fix", "ruff_format" },
		sh = { "shfmt" },
		bash = { "shfmt" },
		typst = { "tinymist" },
		json = { lsp_format = "fallback" },
		toml = { lsp_format = "fallback" },
	},
	format_on_save = function()
		if vim.g.autoformat == false then
			return nil
		end
		return { timeout_ms = 2000, lsp_format = "fallback" }
	end,
})

vim.keymap.set({ "n", "v" }, "<leader>cf", function()
	conform.format({ async = true, lsp_format = "fallback" })
end, { desc = "Format buffer or selection" })

vim.keymap.set("n", "<leader>uf", function()
	vim.g.autoformat = not (vim.g.autoformat ~= false)
	vim.notify("Format on save: " .. (vim.g.autoformat and "ON" or "OFF"), vim.log.levels.INFO, { title = "Conform" })
end, { desc = "Toggle format on save" })
