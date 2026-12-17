local has_nerd_font = vim.g.have_nerd_font ~= false

local function setup_dashboard_highlights()
	vim.api.nvim_set_hl(0, "SnacksDashboardLogoBlue", { fg = "#5fb0e5" })
	vim.api.nvim_set_hl(0, "SnacksDashboardLogoGreen", { fg = "#81c862" })
	vim.api.nvim_set_hl(0, "SnacksDashboardLogoGreenDark", { fg = "#57a64a" })
end

setup_dashboard_highlights()
vim.api.nvim_create_autocmd("ColorScheme", {
	group = vim.api.nvim_create_augroup("UserSnacksDashboardHl", { clear = true }),
	callback = setup_dashboard_highlights,
})

local dashboard_logo = has_nerd_font
		and {
			{ " ▄", hl = "SnacksDashboardLogoBlue" },
			{ "█▄", hl = "SnacksDashboardLogoGreen" },
			{ "       " },
			{ "█▄ \n", hl = "SnacksDashboardLogoGreenDark" },
			{ "███", hl = "SnacksDashboardLogoBlue" },
			{ "██▄", hl = "SnacksDashboardLogoGreen" },
			{ "     " },
			{ "███\n", hl = "SnacksDashboardLogoGreenDark" },
			{ "███", hl = "SnacksDashboardLogoBlue" },
			{ " ▀██▄", hl = "SnacksDashboardLogoGreen" },
			{ "   " },
			{ "███\n", hl = "SnacksDashboardLogoGreenDark" },
			{ "███", hl = "SnacksDashboardLogoBlue" },
			{ "   ▀██▄", hl = "SnacksDashboardLogoGreen" },
			{ " " },
			{ "███\n", hl = "SnacksDashboardLogoGreenDark" },
			{ "███", hl = "SnacksDashboardLogoBlue" },
			{ "     ▀██", hl = "SnacksDashboardLogoGreen" },
			{ "███\n", hl = "SnacksDashboardLogoGreenDark" },
			{ "███", hl = "SnacksDashboardLogoBlue" },
			{ "       ▀", hl = "SnacksDashboardLogoGreen" },
			{ "███\n", hl = "SnacksDashboardLogoGreenDark" },
			{ " ▀█", hl = "SnacksDashboardLogoBlue" },
			{ "        " },
			{ "██▀", hl = "SnacksDashboardLogoGreenDark" },
		}
	or {
		{ "|", hl = "SnacksDashboardLogoBlue" },
		{ "\\", hl = "SnacksDashboardLogoGreen" },
		{ "    " },
		{ "|\n", hl = "SnacksDashboardLogoGreenDark" },
		{ "|", hl = "SnacksDashboardLogoBlue" },
		{ " \\", hl = "SnacksDashboardLogoGreen" },
		{ "   " },
		{ "|\n", hl = "SnacksDashboardLogoGreenDark" },
		{ "|", hl = "SnacksDashboardLogoBlue" },
		{ "  \\", hl = "SnacksDashboardLogoGreen" },
		{ "  " },
		{ "|\n", hl = "SnacksDashboardLogoGreenDark" },
		{ "|", hl = "SnacksDashboardLogoBlue" },
		{ "   \\", hl = "SnacksDashboardLogoGreen" },
		{ " " },
		{ "|\n", hl = "SnacksDashboardLogoGreenDark" },
		{ "|", hl = "SnacksDashboardLogoBlue" },
		{ "    \\", hl = "SnacksDashboardLogoGreen" },
		{ "|", hl = "SnacksDashboardLogoGreenDark" },
	}

require("snacks").setup({
	bigfile = { enabled = true },
	bufdelete = { enabled = true },
	dashboard = {
		enabled = true,
		preset = {
			keys = {
				{ icon = has_nerd_font and " " or "[f] ", key = "f", desc = "Find File", action = ":lua Snacks.picker.files()" },
				{ icon = has_nerd_font and " " or "[n] ", key = "n", desc = "New File", action = ":ene | startinsert" },
				{ icon = has_nerd_font and " " or "[g] ", key = "g", desc = "Find Text", action = ":lua Snacks.picker.grep()" },
				{ icon = has_nerd_font and " " or "[r] ", key = "r", desc = "Recent Files", action = ":lua Snacks.picker.recent()" },
				{ icon = has_nerd_font and " " or "[c] ", key = "c", desc = "Config", action = ":lua Snacks.picker.files({ cwd = vim.fn.stdpath('config') })" },
				{ icon = has_nerd_font and "󰓦 " or "[s] ", key = "s", desc = "Sync Config", action = ":ConfigSync" },
				{ icon = has_nerd_font and "󰚰 " or "[u] ", key = "u", desc = "Update Plugins", action = ":lua vim.pack.update()" },
				{ icon = has_nerd_font and " " or "[q] ", key = "q", desc = "Quit", action = ":qa" },
			},
		},
		sections = {
			{ align = "center", padding = 2, text = dashboard_logo },
			{ section = "keys", gap = 1, padding = 1 },
			function()
				local ver = vim.version()
				local count = #vim.pack.get()
				return {
					align = "center",
					text = {
						{ "Neovim ", hl = "footer" },
						{ string.format("v%d.%d.%d", ver.major, ver.minor, ver.patch), hl = "special" },
						{ has_nerd_font and " • " or " - ", hl = "footer" },
						{ tostring(count), hl = "special" },
						{ " vim.pack plugins", hl = "footer" },
					},
				}
			end,
		},
	},
	explorer = { enabled = true },
	gh = { enabled = true },
	indent = { enabled = false }, -- handled by hlchunk.nvim
	input = { enabled = true },
	lazygit = { enabled = true },
	notifier = { enabled = true },
	picker = { enabled = true },
	quickfile = { enabled = true },
	terminal = {
		enabled = true,
		win = { position = "bottom" },
	},
	scroll = {
		enabled = true,
		filter = function(buf)
			for _, win in ipairs(vim.fn.win_findbuf(buf)) do
				if vim.wo[win].diff then
					return false
				end
			end
			return vim.g.snacks_scroll ~= false and vim.b[buf].snacks_scroll ~= false and vim.bo[buf].buftype ~= "terminal"
		end,
	},
})

vim.keymap.set("n", "<leader><space>", function()
	Snacks.picker.files()
end, { desc = "Find files" })
vim.keymap.set("n", "<leader>ff", function()
	Snacks.picker.files()
end, { desc = "Find files" })
vim.keymap.set("n", "<leader>/", function()
	Snacks.picker.grep()
end, { desc = "Grep" })
vim.keymap.set("n", "<leader>fg", function()
	Snacks.picker.grep()
end, { desc = "Live grep" })
vim.keymap.set("n", "<leader>fb", function()
	Snacks.picker.buffers()
end, { desc = "Find buffers" })
vim.keymap.set("n", "<leader>,", function()
	Snacks.picker.buffers()
end, { desc = "Switch buffer" })
vim.keymap.set("n", "<leader>fr", function()
	Snacks.picker.recent()
end, { desc = "Recent files" })
vim.keymap.set("n", "<leader>fh", function()
	Snacks.picker.help()
end, { desc = "Help tags" })
vim.keymap.set("n", "<leader>e", function()
	Snacks.explorer()
end, { desc = "Toggle file explorer" })
vim.keymap.set("n", "<leader>gg", function()
	Snacks.lazygit()
end, { desc = "Lazygit" })
vim.keymap.set("n", "<leader>gi", function()
	Snacks.picker.gh_issue()
end, { desc = "GitHub Issues (open)" })
vim.keymap.set("n", "<leader>gI", function()
	Snacks.picker.gh_issue({ state = "all" })
end, { desc = "GitHub Issues (all)" })
vim.keymap.set("n", "<leader>gp", function()
	Snacks.picker.gh_pr()
end, { desc = "GitHub Pull Requests (open)" })
vim.keymap.set("n", "<leader>gP", function()
	Snacks.picker.gh_pr({ state = "all" })
end, { desc = "GitHub Pull Requests (all)" })
vim.keymap.set("n", "<leader>un", function()
	Snacks.notifier.hide()
end, { desc = "Dismiss notifications" })
vim.keymap.set("n", "<leader>n", function()
	Snacks.notifier.show_history()
end, { desc = "Notification history" })

vim.api.nvim_create_user_command("Term", function(opts)
	local cmd = opts.args ~= "" and opts.args or nil
	Snacks.terminal.toggle(cmd, { win = { position = "bottom" } })
end, { nargs = "*", desc = "Toggle bottom terminal" })

vim.keymap.set({ "n", "t" }, "<C-/>", function()
	Snacks.terminal.toggle(nil, { win = { position = "bottom" } })
end, { desc = "Toggle terminal" })
vim.keymap.set({ "n", "t" }, "<C-_>", function()
	Snacks.terminal.toggle(nil, { win = { position = "bottom" } })
end, { desc = "Toggle terminal" })
