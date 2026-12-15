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

-- Repair dangling query symlinks left behind when migrating from another plugin manager (e.g. lazy.nvim).
local function repair_query_links()
	local ok_cfg, ts_cfg = pcall(require, "nvim-treesitter.config")
	local ok_inst, ts_inst = pcall(require, "nvim-treesitter.install")
	if not ok_cfg or not ok_inst then
		return
	end
	local queries_dir = ts_cfg.get_install_dir("queries")
	if not vim.uv.fs_stat(queries_dir) then
		return
	end
	for lang in vim.fs.dir(queries_dir) do
		local path = vim.fs.joinpath(queries_dir, lang)
		if not vim.uv.fs_stat(path) then
			vim.uv.fs_unlink(path)
			local target = ts_inst.get_package_path("runtime", "queries", lang)
			if vim.uv.fs_stat(target) then
				vim.uv.fs_symlink(target, path, { dir = true, junction = true })
			end
		end
	end
end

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

	local queries_dir = require("nvim-treesitter.config").get_install_dir("queries")
	local missing_new, missing_queries = {}, {}
	for _, lang in ipairs(parsers) do
		if not installed[lang] then
			table.insert(missing_new, lang)
		elseif #vim.treesitter.query.get_files(lang, "highlights") == 0 and not vim.uv.fs_stat(vim.fs.joinpath(queries_dir, lang)) then
			table.insert(missing_queries, lang)
		end
	end
	return missing_new, missing_queries
end

local function ensure_treesitter(wait_for_completion)
	repair_query_links()
	local missing_new, missing_queries = missing_parsers()
	local tasks = {}
	if #missing_new > 0 then
		table.insert(tasks, ts.install(missing_new))
	end
	if #missing_queries > 0 then
		table.insert(tasks, ts.install(missing_queries, { force = true }))
	end
	if wait_for_completion then
		for _, task in ipairs(tasks) do
			if task and type(task.wait) == "function" then
				task:wait(300000)
			end
		end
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
