local M = {}

local function get_config_dir()
	return vim.fn.stdpath("config")
end

local function write_stamp(stamp_path, timestamp)
	local f = io.open(stamp_path, "w")
	if f then
		f:write(tostring(timestamp))
		f:close()
	end
end

function M.clean_packs()
	local inactive = {}
	for _, pkg in ipairs(vim.pack.get()) do
		if not pkg.active then
			table.insert(inactive, pkg.spec.name)
		end
	end
	if #inactive == 0 then
		return 0, {}
	end
	vim.pack.del(inactive)
	return #inactive, inactive
end

local function restore_lockfile_and_clean()
	vim.pack.update(nil, { target = "lockfile", force = true })
	M.clean_packs()
end

function M.sync_ai(quiet)
	local script = get_config_dir() .. "/scripts/sync_ai.sh"
	if not vim.uv.fs_stat(script) then
		if not quiet then
			vim.notify("Missing script: " .. script, vim.log.levels.WARN, { title = "AiSync" })
		end
		return
	end
	vim.system({ "bash", script }, { text = true }, function(obj)
		vim.schedule(function()
			if obj.code ~= 0 then
				vim.notify("AiSync failed:\n" .. (obj.stderr or obj.stdout or ""), vim.log.levels.ERROR, { title = "AiSync" })
				return
			end
			local out = vim.trim(obj.stdout or "")
			if not quiet then
				vim.notify(out ~= "" and out or "AI rules and skills links are up to date.", vim.log.levels.INFO, { title = "AiSync" })
			elseif out ~= "" then
				vim.notify(out, vim.log.levels.INFO, { title = "AiSync" })
			end
		end)
	end)
end

local function check_ai_links()
	local ai_dir = get_config_dir() .. "/ai"
	local home = vim.uv.os_homedir() or vim.env.HOME or ""
	if home == "" or not vim.uv.fs_stat(ai_dir .. "/AGENTS.md") then
		return false, "ai/AGENTS.md not found"
	end

	local expected = {
		{ src = ai_dir .. "/AGENTS.md", dst = home .. "/.claude/CLAUDE.md" },
		{ src = ai_dir .. "/AGENTS.md", dst = home .. "/.gemini/config/rules/AGENTS.md" },
		{ src = ai_dir .. "/AGENTS.md", dst = home .. "/.gemini/GEMINI.md" },
	}
	local statusline_src = ai_dir .. "/statusline/statusline.sh"
	if vim.uv.fs_stat(statusline_src) then
		table.insert(expected, { src = statusline_src, dst = home .. "/.claude/statusline-command.sh" })
		table.insert(expected, { src = statusline_src, dst = home .. "/.gemini/statusline.sh" })
	end

	local skills_dir = ai_dir .. "/skills"
	local handle = vim.uv.fs_scandir(skills_dir)
	if handle then
		while true do
			local name, kind = vim.uv.fs_scandir_next(handle)
			if not name then
				break
			end
			if kind == "directory" then
				local skill_src = skills_dir .. "/" .. name
				if vim.uv.fs_stat(skill_src .. "/SKILL.md") then
					table.insert(expected, { src = skill_src, dst = home .. "/.claude/skills/" .. name })
					table.insert(expected, { src = skill_src, dst = home .. "/.gemini/config/skills/" .. name })
					table.insert(expected, { src = skill_src, dst = home .. "/.gemini/skills/" .. name })
				end
			end
		end
	end

	local bad = {}
	for _, pair in ipairs(expected) do
		local src_real = vim.uv.fs_realpath(pair.src)
		local dst_real = vim.uv.fs_realpath(pair.dst)
		if not src_real or dst_real ~= src_real then
			table.insert(bad, pair.dst)
		end
	end

	if #bad > 0 then
		return false, string.format("%d link(s) missing/outdated", #bad)
	end
	return true, string.format("%d links OK", #expected)
end

-- Safe 24h auto-sync: pulls only when upstream is ahead and working tree is clean,
-- then restores plugins strictly to nvim-pack-lock.json.
function M.check_and_sync()
	local config_dir = get_config_dir()
	local stamp = vim.fn.stdpath("state") .. "/config-sync-stamp"
	local now = os.time()
	local last = 0
	local f = io.open(stamp, "r")
	if f then
		last = tonumber(f:read("*l") or "0") or 0
		f:close()
	end
	if now - last < 24 * 60 * 60 then
		return
	end

	vim.system({ "git", "-C", config_dir, "fetch", "--quiet" }, { text = true }, function(fetch_obj)
		if fetch_obj.code ~= 0 then
			return
		end
		write_stamp(stamp, now)

		vim.system({ "git", "-C", config_dir, "rev-list", "HEAD..@{u}", "--count" }, { text = true }, function(count_obj)
			if count_obj.code ~= 0 then
				return
			end
			local count = tonumber(vim.trim(count_obj.stdout or ""))
			if not count or count == 0 then
				return
			end

			vim.system({ "git", "-C", config_dir, "status", "--porcelain" }, { text = true }, function(status_obj)
				if status_obj.code ~= 0 then
					return
				end
				local dirty = vim.trim(status_obj.stdout or "") ~= ""
				if dirty then
					vim.schedule(function()
						vim.notify(string.format("Neovim config has %d upstream updates (local changes present). Run :ConfigSync.", count), vim.log.levels.INFO, { title = "Neovim Sync" })
					end)
					return
				end

				vim.system({ "git", "-C", config_dir, "pull", "--ff-only" }, { text = true }, function(pull_obj)
					vim.schedule(function()
						if pull_obj.code == 0 then
							restore_lockfile_and_clean()
							M.sync_ai(true)
							vim.notify(string.format("Synced Neovim config (%d commits) and restored lockfile. Restart recommended.", count), vim.log.levels.INFO, { title = "Neovim Sync" })
						else
							vim.notify(string.format("Neovim config has %d upstream updates (ff-only skipped). Run :ConfigSync.", count), vim.log.levels.WARN, { title = "Neovim Sync" })
						end
					end)
				end)
			end)
		end)
	end)
end

local function find_binary(names)
	local mason_bin = vim.fn.stdpath("data") .. "/mason/bin/"
	for _, name in ipairs(names) do
		local path = vim.fn.exepath(name)
		if path ~= "" then
			return path
		end
		local mason_path = mason_bin .. name
		if vim.fn.executable(mason_path) == 1 then
			return mason_path
		end
	end
	return nil
end

local function has_nerd_font()
	if vim.fn.executable("fc-list") == 1 then
		local fonts = vim.fn.systemlist({ "fc-list", ":family" })
		for _, font in ipairs(fonts) do
			if font:lower():match("nerd") then
				return true
			end
		end
	end
	if vim.uv.os_uname().sysname == "Darwin" then
		local font_dirs = {
			vim.fn.expand("~/Library/Fonts"),
			"/Library/Fonts",
		}
		for _, dir in ipairs(font_dirs) do
			if vim.fn.isdirectory(dir) == 1 then
				local matches = vim.fn.globpath(dir, "*Nerd*", false, true)
				if #matches > 0 then
					return true
				end
				matches = vim.fn.globpath(dir, "*nerd*", false, true)
				if #matches > 0 then
					return true
				end
			end
		end
	end
	return false
end

function M.doctor()
	local checks = {
		{ names = { "git" }, label = "git", why = "config sync and vim.pack" },
		{ names = { "curl" }, label = "curl", why = "downloads and Mason" },
		{ names = { "rg" }, label = "rg", why = "Snacks grep picker" },
		{ names = { "fd", "fdfind" }, label = "fd", why = "Snacks file finder" },
		{ names = { "lazygit" }, label = "lazygit", why = "<leader>gg Git UI" },
		{ names = { "tree-sitter" }, label = "tree-sitter", why = "Treesitter parser compilation" },
		{ names = { "node" }, label = "node", why = "Node-based Mason LSPs" },
		{ names = { "npm" }, label = "npm", why = "Mason npm installs" },
		{ names = { "clangd" }, label = "clangd", why = "C/C++ LSP" },
		{ names = { "clang-format" }, label = "clang-format", why = "C/C++ formatter" },
		{ names = { "codelldb" }, label = "codelldb", why = "C/C++ debugger" },
		{ names = { "basedpyright-langserver" }, label = "basedpyright", why = "Python LSP" },
		{ names = { "ruff" }, label = "ruff", why = "Python lint & format" },
		{ names = { "lua-language-server" }, label = "lua-language-server", why = "Lua LSP" },
		{ names = { "stylua" }, label = "stylua", why = "Lua formatter" },
		{ names = { "bash-language-server" }, label = "bash-language-server", why = "Bash LSP" },
		{ names = { "shfmt" }, label = "shfmt", why = "Shell formatter" },
		{ names = { "shellcheck" }, label = "shellcheck", why = "Shell linter" },
		{ names = { "vscode-json-language-server" }, label = "json-lsp", why = "JSON LSP" },
		{ names = { "marksman" }, label = "marksman", why = "Markdown LSP" },
		{ names = { "taplo" }, label = "taplo", why = "TOML LSP" },
		{ names = { "texlab" }, label = "texlab", why = "LaTeX LSP" },
		{ names = { "tinymist" }, label = "tinymist", why = "Typst LSP & formatter" },
		{ names = { "elan" }, label = "elan (optional)", why = "Lean 4 toolchain", optional = true },
		{ names = { "lake" }, label = "lake (optional)", why = "Lean 4 build/LSP", optional = true },
		{ names = { "gh" }, label = "gh (optional)", why = "Snacks.gh GitHub PRs/issues", optional = true },
		{ names = { "agy" }, label = "agy (optional)", why = "Sidekick AI CLI", optional = true },
		{ names = { "claude" }, label = "claude (optional)", why = "Sidekick AI CLI", optional = true },
		{ names = { "gemini" }, label = "gemini (optional)", why = "Sidekick AI CLI", optional = true },
	}

	local ver = vim.version()
	local ver_str = string.format("%d.%d.%d", ver.major, ver.minor, ver.patch)
	local lines = {
		"=== ConfigDoctor ===",
		"",
		string.format("  %s Neovim %s (need >= 0.13.0)", vim.fn.has("nvim-0.13") == 1 and "OK" or "WARN", ver_str),
		string.format("  OK vim.pack packages: %d", #vim.pack.get()),
		"",
	}

	local ok_lines, missing_lines, opt_missing = {}, {}, {}
	for _, c in ipairs(checks) do
		local path = find_binary(c.names)
		if path then
			table.insert(ok_lines, string.format("  OK   %-24s %s", c.label, path))
		elseif c.optional then
			table.insert(opt_missing, string.format("  OPT  %-24s (%s)", c.label, c.why))
		else
			table.insert(missing_lines, string.format("  MISS %-24s (%s)", c.label, c.why))
		end
	end

	vim.list_extend(lines, ok_lines)
	if #missing_lines > 0 then
		table.insert(lines, "")
		table.insert(lines, "Missing required:")
		vim.list_extend(lines, missing_lines)
	end
	if #opt_missing > 0 then
		table.insert(lines, "")
		table.insert(lines, "Optional not installed:")
		vim.list_extend(lines, opt_missing)
	end

	table.insert(lines, "")
	table.insert(lines, has_nerd_font() and "  OK   Nerd Font detected" or "  WARN No Nerd Font found -- icons may render as boxes")
	local ai_ok, ai_msg = check_ai_links()
	if ai_ok then
		table.insert(lines, "  OK   AI rules & skills links (" .. ai_msg .. ")")
	else
		table.insert(lines, "  WARN AI links missing/outdated (" .. ai_msg .. ") -- run :AiSync or ./scripts/sync_ai.sh")
	end
	if #missing_lines > 0 then
		table.insert(lines, "")
		table.insert(lines, "Fix: run ./scripts/install.sh for system CLI tools or :MasonEnsureInstalled for LSP/formatters.")
	end

	local level = #missing_lines > 0 and vim.log.levels.WARN or vim.log.levels.INFO
	vim.notify(table.concat(lines, "\n"), level, { title = "ConfigDoctor" })
end

function M.setup()
	vim.api.nvim_create_user_command("PackClean", function()
		local count, removed = M.clean_packs()
		if count == 0 then
			vim.notify("No inactive vim.pack plugins to remove.", vim.log.levels.INFO, { title = "PackClean" })
		else
			vim.notify("Removed inactive plugins: " .. table.concat(removed, ", "), vim.log.levels.INFO, { title = "PackClean" })
		end
	end, { desc = "Remove inactive plugins managed by vim.pack" })

	vim.api.nvim_create_user_command("ConfigSync", function()
		local config_dir = get_config_dir()
		vim.notify("Syncing Neovim config...", vim.log.levels.INFO, { title = "ConfigSync" })
		vim.system({ "git", "-C", config_dir, "pull", "--rebase", "--autostash" }, { text = true }, function(obj)
			vim.schedule(function()
				if obj.code ~= 0 then
					vim.notify("ConfigSync failed:\n" .. (obj.stderr or ""), vim.log.levels.ERROR, { title = "ConfigSync" })
					return
				end
				restore_lockfile_and_clean()
				M.sync_ai(true)
				vim.notify("Config synced and lockfile restored. Restart Neovim recommended.", vim.log.levels.INFO, { title = "ConfigSync" })
			end)
		end)
	end, { desc = "Pull config updates and restore vim.pack lockfile" })

	vim.api.nvim_create_user_command("AiSync", function()
		M.sync_ai(false)
	end, { desc = "Sync shared AI rules and skills symlinks" })

	vim.api.nvim_create_user_command("ConfigStatus", function()
		local config_dir = get_config_dir()
		vim.system({ "git", "-C", config_dir, "status", "-sb" }, { text = true }, function(obj)
			vim.schedule(function()
				local msg = obj.code == 0 and vim.trim(obj.stdout or "") or (obj.stderr or "git status failed")
				vim.notify(msg, vim.log.levels.INFO, { title = "ConfigStatus" })
			end)
		end)
	end, { desc = "Show git status of Neovim config repository" })

	vim.api.nvim_create_user_command("ConfigDoctor", M.doctor, {
		desc = "Verify Neovim version, external binaries, Mason tools, and Nerd Font",
	})

	M.check_and_sync()
end

return M
