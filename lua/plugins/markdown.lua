local filetypes = { "markdown", "quarto", "rmd" }

require("markview").setup({
	preview = {
		filetypes = filetypes,
		icon_provider = "mini",
	},
})

-- Prose stays readable: wrap at word boundaries, no spell underlines on technical terms.
vim.api.nvim_create_autocmd("FileType", {
	group = vim.api.nvim_create_augroup("UserMarkdownView", { clear = true }),
	pattern = filetypes,
	callback = function()
		vim.opt_local.wrap = true
		vim.opt_local.linebreak = true
		vim.opt_local.spell = false
	end,
})
