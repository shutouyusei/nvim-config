local group = vim.api.nvim_create_augroup("UserConfigAutocmds", { clear = true })

-- Highlight on yank
vim.api.nvim_create_autocmd("TextYankPost", {
	group = group,
	callback = function()
		vim.hl.on_yank()
	end,
})

-- Resize splits automatically when terminal window resizes
vim.api.nvim_create_autocmd("VimResized", {
	group = group,
	callback = function()
		local current_tab = vim.fn.tabpagenr()
		vim.cmd("tabdo wincmd =")
		vim.cmd("tabnext " .. current_tab)
	end,
})

-- Close utility buffers with q
vim.api.nvim_create_autocmd("FileType", {
	group = group,
	pattern = { "help", "qf", "checkhealth", "man", "notify", "lspinfo" },
	callback = function(event)
		vim.bo[event.buf].buflisted = false
		vim.keymap.set("n", "q", "<cmd>close<cr>", { buffer = event.buf, silent = true, desc = "Close window" })
	end,
})

-- Enable native Treesitter highlighting, folding, and indent when a parser exists
vim.api.nvim_create_autocmd("FileType", {
	group = group,
	callback = function(args)
		local ok_start = pcall(vim.treesitter.start, args.buf)
		if not ok_start then
			return
		end
		if pcall(vim.treesitter.get_parser, args.buf) then
			vim.wo[0][0].foldmethod = "expr"
			vim.wo[0][0].foldexpr = "v:lua.vim.treesitter.foldexpr()"
		end
		if package.loaded["nvim-treesitter"] then
			pcall(function()
				vim.bo[args.buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
			end)
		end
	end,
})

-- Disable spell checking in non-prose UI/terminal buffers
vim.api.nvim_create_autocmd({ "TermOpen", "FileType" }, {
	group = group,
	pattern = { "*", "qf", "codediff-explorer", "codediff-history" },
	callback = function(event)
		if vim.bo[event.buf].buftype ~= "" then
			vim.opt_local.spell = false
		end
	end,
})

-- Auto-reload buffers when files are changed externally (e.g. by AI CLI agents)
vim.api.nvim_create_autocmd({ "FocusGained", "TermClose", "TermLeave", "BufEnter" }, {
	group = group,
	callback = function()
		if vim.bo.buftype ~= "nofile" and vim.fn.getcmdwintype() == "" and vim.fn.mode() ~= "c" then
			vim.cmd("checktime")
		end
	end,
})
