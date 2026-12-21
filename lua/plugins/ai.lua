require("sidekick").setup({
	nes = { enabled = false },
	cli = {
		tools = {
			agy = { cmd = { "agy" } },
			claude = { cmd = { "claude" } },
			claude_agents = { cmd = { "claude", "agents" } },
			gemini = { cmd = { "gemini" } },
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

vim.api.nvim_create_user_command("ResearchInit", function(opts)
	local target = opts.args ~= "" and vim.fn.fnamemodify(opts.args, ":p") or vim.fn.getcwd()
	target = target:gsub("/+$", "")
	if vim.fn.isdirectory(target) == 0 then
		vim.fn.mkdir(target, "p")
	end

	local template_dir = vim.fn.stdpath("config") .. "/ai/templates"
	local files = {
		{ src = "AGENTS.md", dst = "AGENTS.md" },
		{ src = "program.md", dst = "program.md" },
		{ src = "results.tsv", dst = "results.tsv" },
		{ src = "memory.md", dst = "docs/memory.md" },
	}
	local created, skipped = {}, {}

	local function copy_file(src, dst)
		local src_f = io.open(src, "rb")
		if not src_f then
			return false, "missing template: " .. src
		end
		local content = src_f:read("*a")
		src_f:close()
		local parent = vim.fn.fnamemodify(dst, ":h")
		if vim.fn.isdirectory(parent) == 0 then
			vim.fn.mkdir(parent, "p")
		end
		local dst_f = io.open(dst, "wb")
		if not dst_f then
			return false, "failed to write: " .. dst
		end
		dst_f:write(content)
		dst_f:close()
		return true
	end

	for _, entry in ipairs(files) do
		local dst = target .. "/" .. entry.dst
		if vim.uv.fs_lstat(dst) then
			table.insert(skipped, entry.dst)
		else
			local ok, err = copy_file(template_dir .. "/" .. entry.src, dst)
			if ok then
				table.insert(created, entry.dst)
			else
				vim.notify(err, vim.log.levels.ERROR, { title = "ResearchInit" })
				return
			end
		end
	end

	local claude_link = target .. "/CLAUDE.md"
	if vim.uv.fs_lstat(claude_link) then
		table.insert(skipped, "CLAUDE.md")
	else
		local ok, err = vim.uv.fs_symlink("AGENTS.md", claude_link)
		if ok then
			table.insert(created, "CLAUDE.md -> AGENTS.md")
		else
			vim.notify("Failed to link CLAUDE.md: " .. tostring(err), vim.log.levels.ERROR, { title = "ResearchInit" })
			return
		end
	end

	local gitignore_path = target .. "/.gitignore"
	local existing_lines, line_set = {}, {}
	local gi_in = io.open(gitignore_path, "r")
	if gi_in then
		for line in gi_in:lines() do
			table.insert(existing_lines, line)
			line_set[vim.trim(line)] = true
		end
		gi_in:close()
	end

	local required_ignores = { "results.tsv", "run.log" }
	local added_ignores = {}
	for _, entry in ipairs(required_ignores) do
		if not line_set[entry] then
			table.insert(existing_lines, entry)
			table.insert(added_ignores, entry)
		end
	end
	if #added_ignores > 0 then
		local gi_out = io.open(gitignore_path, "w")
		if gi_out then
			gi_out:write(table.concat(existing_lines, "\n") .. "\n")
			gi_out:close()
			table.insert(created, ".gitignore (+" .. table.concat(added_ignores, ", ") .. ")")
		end
	else
		table.insert(skipped, ".gitignore")
	end

	local msg = { "ResearchInit: " .. target }
	if #created > 0 then
		table.insert(msg, "  created: " .. table.concat(created, ", "))
	end
	if #skipped > 0 then
		table.insert(msg, "  skipped (exists): " .. table.concat(skipped, ", "))
	end
	vim.notify(table.concat(msg, "\n"), vim.log.levels.INFO, { title = "ResearchInit" })
end, {
	nargs = "?",
	complete = "dir",
	desc = "Initialize local-Git Karpathy autoresearch templates in directory",
})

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
