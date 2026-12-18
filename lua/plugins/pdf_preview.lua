local uv = vim.uv

local DEFAULT_BRIDGE_PORT = 8766
local DEBOUNCE_MS = 250
local SIOYEK_APP_BIN = "/Applications/sioyek.app/Contents/MacOS/sioyek"
local SOURCE_TO_PDF_EXT = {
	tex = true,
	typ = true,
	rmd = true,
	qmd = true,
	md = true,
}

local sessions = {}
local pending_health = {}

local function notify(msg, level)
	vim.notify(msg, level or vim.log.levels.INFO, { title = "PDF Preview" })
end

local function is_ssh()
	return (vim.env.SSH_CONNECTION or "") ~= "" or (vim.env.SSH_CLIENT or "") ~= "" or (vim.env.SSH_TTY or "") ~= "" or vim.env.NVIM_PDF_FORCE_BRIDGE == "1"
end

local function bridge_port()
	local port = tonumber(vim.env.NVIM_PDF_BRIDGE_PORT)
	if port and port >= 1 and port <= 65535 then
		return math.floor(port)
	end
	return DEFAULT_BRIDGE_PORT
end

local function url_encode(value)
	return (value:gsub("([^%w%._~%-])", function(ch)
		return string.format("%%%02X", string.byte(ch))
	end))
end

local function resolve_pdf_path(arg, silent)
	local target = vim.trim(arg or "")
	if target ~= "" then
		return vim.fn.fnamemodify(target, ":p")
	end

	local buf_path = vim.api.nvim_buf_get_name(0)
	if buf_path == "" then
		if not silent then
			notify("Current buffer has no file path; pass :PdfPreview <file>", vim.log.levels.WARN)
		end
		return nil
	end

	local full_path = vim.fn.fnamemodify(buf_path, ":p")
	local ext = vim.fn.fnamemodify(full_path, ":e"):lower()
	if ext == "pdf" then
		return full_path
	end
	if SOURCE_TO_PDF_EXT[ext] then
		return vim.fn.fnamemodify(full_path, ":r") .. ".pdf"
	end

	if not silent then
		notify("Unsupported file type for PDF preview (expected .pdf, .tex, .typ, .rmd, .qmd, or .md)", vim.log.levels.WARN)
	end
	return nil
end

local function is_complete_pdf(path)
	local stat = uv.fs_stat(path)
	if not stat or stat.type ~= "file" or stat.size < 5 then
		return false
	end

	local fd = uv.fs_open(path, "r", 438)
	if not fd then
		return false
	end

	local ok, result = pcall(function()
		local header = uv.fs_read(fd, 5, 0)
		if header ~= "%PDF-" then
			return false
		end
		local tail_len = math.min(stat.size, 1024)
		local tail = uv.fs_read(fd, tail_len, stat.size - tail_len)
		return type(tail) == "string" and tail:find("%%EOF", 1, true) ~= nil
	end)

	uv.fs_close(fd)
	return ok and result or false
end

local function find_sioyek()
	if vim.fn.executable(SIOYEK_APP_BIN) == 1 then
		return SIOYEK_APP_BIN
	end
	local path_bin = vim.fn.exepath("sioyek")
	if path_bin ~= "" and vim.fn.executable(path_bin) == 1 then
		return path_bin
	end
	return nil
end

local function ensure_sioyek_prefs()
	pcall(function()
		local prefs_path = vim.fn.expand("~/.config/sioyek/prefs_user.config")
		local lines = {}
		if vim.fn.filereadable(prefs_path) == 1 then
			lines = vim.fn.readfile(prefs_path)
			for _, line in ipairs(lines) do
				if line:match("^%s*should_launch_new_window%s") or line:match("^%s*should_launch_new_window$") then
					return
				end
			end
		end

		vim.fn.mkdir(vim.fn.fnamemodify(prefs_path, ":h"), "p")
		table.insert(lines, "should_launch_new_window 1")
		vim.fn.writefile(lines, prefs_path)
	end)
end

local function stop_session(pdf_path, silent)
	local current = sessions[pdf_path]
	if not current then
		return false
	end

	sessions[pdf_path] = nil
	current.active = false

	if current.timer then
		pcall(function()
			current.timer:stop()
			current.timer:close()
		end)
	end
	if current.watcher then
		pcall(function()
			current.watcher:stop()
			current.watcher:close()
		end)
	end

	if not silent then
		notify("Stopped PDF preview: " .. current.basename)
	end
	return true
end

local function stop_all_sessions(silent)
	local paths = vim.tbl_keys(sessions)
	local last_basename = nil
	local count = 0

	for _, pdf_path in ipairs(paths) do
		local current = sessions[pdf_path]
		if current then
			last_basename = current.basename
		end
		if stop_session(pdf_path, true) then
			count = count + 1
		end
	end
	pending_health = {}

	if not silent then
		if count == 0 then
			notify("No active PDF preview watcher")
		elseif count == 1 and last_basename then
			notify("Stopped PDF preview: " .. last_basename)
		else
			notify(string.format("Stopped %d PDF previews", count))
		end
	end
end

local function stop_preview(stop_all)
	if stop_all then
		stop_all_sessions(false)
		return
	end

	local pdf_path = resolve_pdf_path("", true)
	if pdf_path and sessions[pdf_path] then
		stop_session(pdf_path, false)
		return
	end

	stop_all_sessions(false)
end

local function push_pdf(current, force_open)
	if not current.active or sessions[current.pdf_path] ~= current then
		return
	end
	if not is_complete_pdf(current.pdf_path) then
		return
	end

	local should_open = force_open or not current.opened
	if current.pushing then
		current.pending_push = true
		current.pending_open = current.pending_open or should_open
		return
	end

	current.pushing = true
	local open_flag = should_open and "1" or "0"
	local url = string.format("http://127.0.0.1:%d/pdf?key=%s&name=%s&open=%s", current.port, current.key, url_encode(current.basename), open_flag)

	vim.system({ "curl", "-fsS", "--max-time", "15", "-X", "POST", "--data-binary", "@" .. current.pdf_path, url }, { text = true }, function(res)
		vim.schedule(function()
			current.pushing = false
			if not current.active or sessions[current.pdf_path] ~= current then
				return
			end

			if res.code == 0 then
				if should_open then
					current.opened = true
				end
			else
				local err = vim.trim(res.stderr or "")
				notify("Failed to push PDF to local bridge" .. (err ~= "" and (": " .. err) or ""), vim.log.levels.WARN)
			end

			if current.pending_push then
				local next_open = current.pending_open
				current.pending_push = false
				current.pending_open = false
				push_pdf(current, next_open)
			end
		end)
	end)
end

local function start_remote_watcher(pdf_path, port)
	local dir = vim.fn.fnamemodify(pdf_path, ":h")
	local basename = vim.fn.fnamemodify(pdf_path, ":t")
	local key = vim.fn.sha256(pdf_path):sub(1, 10)

	local watcher, watcher_err = uv.new_fs_event()
	if not watcher then
		notify("Failed to create filesystem watcher: " .. tostring(watcher_err), vim.log.levels.ERROR)
		return
	end
	local timer = uv.new_timer()
	if not timer then
		pcall(function()
			watcher:close()
		end)
		notify("Failed to create debounce timer", vim.log.levels.ERROR)
		return
	end

	local current = {
		active = true,
		pdf_path = pdf_path,
		basename = basename,
		key = key,
		port = port,
		watcher = watcher,
		timer = timer,
		opened = false,
		pushing = false,
		pending_push = false,
		pending_open = false,
	}
	stop_session(pdf_path, true)
	sessions[pdf_path] = current

	local ok, start_err = watcher:start(dir, {}, function(err, filename)
		if err or not current.active or sessions[current.pdf_path] ~= current then
			return
		end
		if filename and filename ~= "" and filename ~= current.basename then
			return
		end
		timer:stop()
		timer:start(DEBOUNCE_MS, 0, function()
			timer:stop()
			vim.schedule(function()
				push_pdf(current, false)
			end)
		end)
	end)

	if not ok then
		stop_session(pdf_path, true)
		notify("Failed to watch PDF directory: " .. tostring(start_err), vim.log.levels.ERROR)
		return
	end

	if is_complete_pdf(pdf_path) then
		notify("Streaming PDF preview via SSH tunnel: " .. basename)
		push_pdf(current, true)
	else
		notify("Watching for compiled PDF via SSH tunnel: " .. basename)
	end
end

local function open_remote(pdf_path, force_reopen)
	local existing = sessions[pdf_path]
	if existing and existing.active and not force_reopen then
		if existing.opened then
			if is_complete_pdf(pdf_path) then
				push_pdf(existing, false)
			end
			notify("Already previewing (hot-reloading): " .. existing.basename)
		elseif is_complete_pdf(pdf_path) then
			push_pdf(existing, false)
		else
			notify("Already watching for compiled PDF: " .. existing.basename)
		end
		return
	end

	if pending_health[pdf_path] and not force_reopen then
		return
	end

	if vim.fn.executable("curl") ~= 1 then
		notify("curl is required on the remote host for SSH PDF preview", vim.log.levels.ERROR)
		return
	end

	local port = bridge_port()
	pending_health[pdf_path] = true

	vim.system({ "curl", "-fsS", "--max-time", "2", string.format("http://127.0.0.1:%d/health", port) }, { text = true }, function(res)
		vim.schedule(function()
			pending_health[pdf_path] = nil

			local ok, decoded = false, nil
			if res.code == 0 and res.stdout then
				ok, decoded = pcall(vim.json.decode, res.stdout)
			end

			if not ok or type(decoded) ~= "table" or decoded.service ~= "nvim-pdf-bridge" then
				notify(
					string.format(
						"Local PDF bridge is not reachable on 127.0.0.1:%d. Add `RemoteForward 127.0.0.1:%d 127.0.0.1:%d` to ~/.ssh/config and run `~/.config/nvim/scripts/pdf_bridge_server.py --install-launchd` on your Mac.",
						port,
						port,
						port
					),
					vim.log.levels.ERROR
				)
				return
			end

			if sessions[pdf_path] and sessions[pdf_path].active and not force_reopen then
				return
			end

			start_remote_watcher(pdf_path, port)
		end)
	end)
end

local function open_local(pdf_path)
	local stat = uv.fs_stat(pdf_path)
	if not stat or stat.type ~= "file" then
		notify("PDF not found: " .. pdf_path, vim.log.levels.WARN)
		return
	end

	local sioyek_bin = find_sioyek()
	if sioyek_bin then
		ensure_sioyek_prefs()
		local ok, err = pcall(vim.system, { sioyek_bin, pdf_path }, { detach = true })
		if ok then
			notify("Opened in Sioyek: " .. vim.fn.fnamemodify(pdf_path, ":t"))
			return
		end
		notify("Failed to launch Sioyek, falling back to system viewer: " .. tostring(err), vim.log.levels.WARN)
	end

	vim.ui.open(pdf_path)
	notify("Opened PDF: " .. vim.fn.fnamemodify(pdf_path, ":t"))
end

local function preview_pdf(arg, force_reopen)
	local pdf_path = resolve_pdf_path(arg)
	if not pdf_path then
		return
	end

	if is_ssh() then
		open_remote(pdf_path, force_reopen)
	else
		open_local(pdf_path)
	end
end

vim.api.nvim_create_user_command("PdfPreview", function(opts)
	preview_pdf(opts.args, opts.bang)
end, {
	nargs = "?",
	bang = true,
	complete = "file",
	desc = "Open PDF preview in Sioyek (uses SSH bridge when remote)",
})

vim.api.nvim_create_user_command("PdfPreviewStop", function(opts)
	stop_preview(opts.bang)
end, {
	bang = true,
	desc = "Stop remote PDF preview hot-reload watcher",
})

vim.keymap.set("n", "<leader>cp", function()
	preview_pdf("")
end, { desc = "PDF preview (hot reload)" })

vim.keymap.set("n", "<leader>cP", function()
	stop_preview(false)
end, { desc = "Stop PDF preview" })

vim.api.nvim_create_autocmd("BufReadCmd", {
	group = vim.api.nvim_create_augroup("UserPdfPreviewOpen", { clear = true }),
	pattern = { "*.pdf", "*.PDF" },
	callback = function(args)
		local buf = args.buf
		local buf_name = vim.api.nvim_buf_get_name(buf)
		if buf_name == "" or buf_name:match("^%w+://") then
			return
		end

		vim.bo[buf].buftype = "nofile"
		vim.bo[buf].bufhidden = "wipe"
		vim.bo[buf].swapfile = false
		vim.bo[buf].buflisted = false
		vim.bo[buf].modifiable = false

		preview_pdf(vim.fn.fnamemodify(buf_name, ":p"))

		vim.schedule(function()
			if not vim.api.nvim_buf_is_valid(buf) then
				return
			end

			local fallback_buf = nil
			local alt = vim.fn.bufnr("#")
			if alt > 0 and alt ~= buf and vim.api.nvim_buf_is_valid(alt) and vim.bo[alt].buflisted then
				fallback_buf = alt
			else
				for _, b in ipairs(vim.api.nvim_list_bufs()) do
					if b ~= buf and vim.api.nvim_buf_is_valid(b) and vim.bo[b].buflisted then
						fallback_buf = b
						break
					end
				end
			end
			if not fallback_buf then
				fallback_buf = vim.api.nvim_create_buf(true, false)
			end

			for _, win in ipairs(vim.fn.win_findbuf(buf)) do
				pcall(vim.api.nvim_win_set_buf, win, fallback_buf)
			end
			pcall(vim.api.nvim_buf_delete, buf, { force = true })
		end)
	end,
})

vim.api.nvim_create_autocmd("VimLeavePre", {
	group = vim.api.nvim_create_augroup("UserPdfPreviewCleanup", { clear = true }),
	callback = function()
		stop_all_sessions(true)
	end,
})
