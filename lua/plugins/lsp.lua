require("mason").setup()

local mason_tools = {
	-- Language servers
	"clangd",
	"basedpyright",
	"ruff",
	"lua-language-server",
	"bash-language-server",
	"json-lsp",
	"marksman",
	"taplo",
	"texlab",
	"tinymist",
	-- Formatters, linters & debuggers
	"stylua",
	"clang-format",
	"shfmt",
	"shellcheck",
	"codelldb",
}

local function ensure_mason_tools(wait_for_completion)
	local mr = require("mason-registry")
	local done = false
	mr.refresh(function()
		local pending = 0
		for _, tool in ipairs(mason_tools) do
			local ok, pkg = pcall(mr.get_package, tool)
			if ok and not pkg:is_installed() and not pkg:is_installing() then
				pending = pending + 1
				pkg:install({}, function()
					pending = pending - 1
					if pending == 0 then
						done = true
					end
				end)
			end
		end
		if pending == 0 then
			done = true
		end
	end)
	if wait_for_completion then
		vim.wait(300000, function()
			return done
		end, 200)
	end
end

vim.api.nvim_create_user_command("MasonEnsureInstalled", function()
	local is_headless = #vim.api.nvim_list_uis() == 0
	ensure_mason_tools(is_headless)
end, { desc = "Install all configured Mason tools" })

-- On interactive startup, install any missing Mason tools asynchronously
if #vim.api.nvim_list_uis() > 0 then
	vim.defer_fn(function()
		ensure_mason_tools(false)
	end, 500)
end

require("mason-lspconfig").setup({
	automatic_enable = false,
})

vim.lsp.config("*", {
	capabilities = require("blink.cmp").get_lsp_capabilities(),
})

vim.lsp.config("clangd", {
	cmd = {
		"clangd",
		"--background-index",
		"--clang-tidy",
		"--header-insertion=iwyu",
		"--completion-style=detailed",
		"--function-arg-placeholders",
		"--fallback-style=llvm",
	},
	capabilities = {
		offsetEncoding = { "utf-16" },
	},
	init_options = {
		usePlaceholders = true,
		completeUnimported = true,
		clangdFileStatus = true,
	},
	root_markers = {
		"compile_commands.json",
		"compile_flags.txt",
		".clangd",
		"Makefile",
		"CMakeLists.txt",
		"meson.build",
		"build.ninja",
		".git",
	},
})

require("clangd_extensions").setup({})

vim.lsp.config("lua_ls", {
	settings = {
		Lua = {
			runtime = { version = "LuaJIT" },
			workspace = {
				checkThirdParty = false,
				library = { vim.env.VIMRUNTIME },
			},
			telemetry = { enable = false },
		},
	},
})

vim.lsp.config("basedpyright", {
	settings = {
		basedpyright = {
			analysis = {
				typeCheckingMode = "standard",
			},
		},
	},
})

vim.lsp.config("tinymist", {
	settings = {
		formatterMode = "typstyle",
	},
})

vim.lsp.enable({
	"clangd",
	"basedpyright",
	"ruff",
	"lua_ls",
	"bashls",
	"jsonls",
	"marksman",
	"taplo",
	"texlab",
	"tinymist",
})

vim.diagnostic.config({
	severity_sort = true,
	virtual_text = {
		spacing = 4,
		prefix = vim.g.have_nerd_font ~= false and "●" or "*",
	},
	float = {
		border = "rounded",
		source = true,
	},
})

vim.api.nvim_create_autocmd("LspAttach", {
	group = vim.api.nvim_create_augroup("UserLspKeymaps", { clear = true }),
	callback = function(event)
		local map = function(lhs, rhs, desc)
			vim.keymap.set("n", lhs, rhs, { buffer = event.buf, desc = desc })
		end

		map("gd", function()
			Snacks.picker.lsp_definitions()
		end, "Goto definition")
		map("gD", vim.lsp.buf.declaration, "Goto declaration")
		map("gr", function()
			Snacks.picker.lsp_references()
		end, "References")
		map("gI", function()
			Snacks.picker.lsp_implementations()
		end, "Goto implementation")
		map("gy", function()
			Snacks.picker.lsp_type_definitions()
		end, "Goto type definition")
		map("K", function()
			vim.lsp.buf.hover({ border = "rounded" })
		end, "Hover documentation")
		map("<leader>ca", vim.lsp.buf.code_action, "Code action")
		map("<leader>cr", vim.lsp.buf.rename, "Rename symbol")
		map("<leader>cd", vim.diagnostic.open_float, "Line diagnostics")
		map("<leader>cs", function()
			Snacks.picker.lsp_symbols()
		end, "Document symbols")
		map("[d", function()
			vim.diagnostic.jump({ count = -1, float = true })
		end, "Previous diagnostic")
		map("]d", function()
			vim.diagnostic.jump({ count = 1, float = true })
		end, "Next diagnostic")

		local client = vim.lsp.get_client_by_id(event.data.client_id)
		if client and client.name == "clangd" then
			map("<leader>ch", "<cmd>LspClangdSwitchSourceHeader<cr>", "Switch source/header (C/C++)")
		end
	end,
})
