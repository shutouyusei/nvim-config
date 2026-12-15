-- Leader keys must be set before plugins load
vim.g.mapleader = " "
vim.g.maplocalleader = "\\"

local function probe_shell_path(shell, flags, timeout_ms)
	local cmd_str = vim.fs.basename(shell) == "fish"
			and 'printf "\\n__NVIM_PATH_START__%s__NVIM_PATH_END__\\n" (string join : $PATH)'
		or 'printf "\\n__NVIM_PATH_START__%s__NVIM_PATH_END__\\n" "$PATH"'
	local ok, obj = pcall(vim.system, { shell, flags, cmd_str }, { text = true, stdin = "", timeout = timeout_ms })
	if not ok or not obj then
		return nil
	end
	local wait_ok, res = pcall(obj.wait, obj)
	if not wait_ok or not res or res.code ~= 0 then
		return nil
	end
	return (res.stdout or ""):match("__NVIM_PATH_START__([^\r\n]+)__NVIM_PATH_END__")
end

-- :connect ssh:// launches nvim over a non-login SSH command, so shell rc files are skipped.
-- Hydrate PATH from the remote login/interactive shell and common user bin dirs before plugins load.
local is_remote_ssh = vim.v.startreason == "remote-ssh"
	or vim.env.__NVIM_STARTREASON == "remote-ssh"
	or vim.env.NVIM_APPNAME == "nvim-remote"
local is_ssh = is_remote_ssh
	or (vim.env.SSH_CONNECTION or "") ~= ""
	or (vim.env.SSH_CLIENT or "") ~= ""
	or (vim.env.SSH_TTY or "") ~= ""

local function hydrate_remote_path()
	if not is_remote_ssh then
		return
	end

	local shell_path = nil
	local shell = vim.env.SHELL or ""
	if shell ~= "" and vim.fn.executable(shell) == 1 then
		shell_path = probe_shell_path(shell, "-lic", 2500) or probe_shell_path(shell, "-lc", 1500)
	end

	local merged, seen = {}, {}
	local function add_dir(dir)
		if dir ~= "" and not seen[dir] then
			seen[dir] = true
			table.insert(merged, dir)
		end
	end
	local function add_path_list(path_str)
		if not path_str or path_str == "" then
			return
		end
		for dir in vim.gsplit(path_str, ":", { plain = true, trimempty = true }) do
			add_dir(dir)
		end
	end

	add_path_list(shell_path)
	add_path_list(vim.env.PATH)

	local fallback_dirs = {}
	local home = vim.uv.os_homedir() or vim.env.HOME or ""
	if home ~= "" then
		vim.list_extend(fallback_dirs, {
			home .. "/.local/bin",
			home .. "/.elan/bin",
			home .. "/.cargo/bin",
			home .. "/.bun/bin",
			home .. "/.volta/bin",
			home .. "/.npm-global/bin",
			home .. "/go/bin",
		})
	end
	vim.list_extend(fallback_dirs, {
		"/home/linuxbrew/.linuxbrew/bin",
		"/opt/homebrew/bin",
	})
	for _, dir in ipairs(fallback_dirs) do
		local stat = vim.uv.fs_stat(dir)
		if stat and stat.type == "directory" then
			add_dir(dir)
		end
	end

	if #merged > 0 then
		vim.env.PATH = table.concat(merged, ":")
	end
end

hydrate_remote_path()

-- Encoding
vim.opt.encoding = "utf-8"
vim.scriptencoding = "utf-8"
vim.opt.fileencoding = "utf-8"
vim.opt.fileencodings = "ucs-bom,utf-8,euc-jp,cp932"

-- Indentation & display
vim.opt.shiftwidth = 4
vim.opt.tabstop = 4
vim.opt.expandtab = true
vim.opt.ambiwidth = "single"

-- UI & editing ergonomics
-- Let Neovim >= 0.10 auto-detect TrueColor so 256-color terminals (Terminal.app, plain SSH) keep valid colors.
local term = vim.env.TERM or ""
vim.g.have_nerd_font = vim.env.NVIM_ASCII ~= "1" and term ~= "linux" and term ~= "dumb"
vim.opt.number = true
vim.opt.relativenumber = true
vim.opt.signcolumn = "yes"
vim.opt.cursorline = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.splitright = true
vim.opt.splitbelow = true
vim.opt.undofile = true
vim.opt.updatetime = 250
vim.opt.timeoutlen = 300
vim.opt.scrolloff = 4
vim.opt.sidescrolloff = 8
-- Over SSH / :connect ssh://, Neovim disables auto-OSC 52 when 'clipboard' is non-empty,
-- and would otherwise fail (headless Linux) or copy to the remote host's clipboard.
-- Send copies to the local terminal via OSC 52, and keep an in-memory cache for paste
-- so p/P never hang or prompt on terminals that block OSC 52 reads (use Cmd+V for local->remote paste).
if is_ssh then
	local osc52 = require("vim.ui.clipboard.osc52")
	local cache = {
		["+"] = { {}, "v" },
		["*"] = { {}, "v" },
	}
	local function osc52_copy(reg)
		local send = osc52.copy(reg)
		return function(lines, regtype)
			cache[reg] = { vim.deepcopy(lines), regtype }
			send(lines)
		end
	end
	local function cached_paste(reg)
		return function()
			return cache[reg]
		end
	end
	vim.g.clipboard = {
		name = "OSC 52 (copy-only)",
		copy = {
			["+"] = osc52_copy("+"),
			["*"] = osc52_copy("*"),
		},
		paste = {
			["+"] = cached_paste("+"),
			["*"] = cached_paste("*"),
		},
		cache_enabled = 0,
	}
end
vim.opt.clipboard = "unnamedplus"
vim.opt.confirm = true
vim.opt.autoread = true

-- Spelling
vim.opt.spell = true
vim.opt.spelllang = { "en_us", "cjk" }

-- Folding (treesitter foldexpr applied per-buffer when parser exists)
vim.opt.foldlevel = 99
vim.opt.foldlevelstart = 99
vim.opt.foldenable = true

-- Opacity
vim.opt.winblend = 10
vim.opt.pumblend = 10
