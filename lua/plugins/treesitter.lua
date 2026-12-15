local parsers = {
	"bash",
	"c",
	"cpp",
	"diff",
	"gitcommit",
	"json",
	"latex",
	"lua",
	"luadoc",
	"markdown",
	"markdown_inline",
	"python",
	"query",
	"regex",
	"toml",
	"typst",
	"vim",
	"vimdoc",
	"yaml",
}

local ts = require("nvim-treesitter")
ts.setup({})

local function missing_parsers()
	local installed = {}
	local ok, list = pcall(function()
		return ts.get_installed("parsers")
	end)
	if ok and type(list) == "table" then
		for _, lang in ipairs(list) do
			installed[lang] = true
		end
	end
	local missing = {}
	for _, lang in ipairs(parsers) do
		if not installed[lang] then
			table.insert(missing, lang)
		end
	end
	return missing
end

local function ensure_treesitter(wait_for_completion)
	local missing = missing_parsers()
	if #missing == 0 then
		return
	end
	local task = ts.install(missing)
	if wait_for_completion and task and type(task.wait) == "function" then
		task:wait(300000)
	end
end

vim.api.nvim_create_user_command("TSEnsureInstalled", function()
	local is_headless = #vim.api.nvim_list_uis() == 0
	ensure_treesitter(is_headless)
end, { desc = "Install configured Treesitter parsers" })

if #vim.api.nvim_list_uis() > 0 then
	vim.defer_fn(function()
		ensure_treesitter(false)
	end, 300)
end
