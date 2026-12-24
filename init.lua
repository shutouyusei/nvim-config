-- Core options (sets leader keys before plugins load)
require("config.options")

-- Pre-plugin configuration (lean.nvim reads vim.g.lean_config during plugin load)
require("plugins.lean")

-- Built-in vim.pack plugin declarations
require("plugins.pack")

-- Plugin configurations
require("plugins.ui")
require("plugins.snacks")
require("plugins.completion")
require("plugins.treesitter")
require("plugins.markdown")
require("plugins.lsp")
require("plugins.format")
require("plugins.git")
require("plugins.trouble")
require("plugins.todo")
require("plugins.ai")
require("plugins.pdf_preview")

-- Core keymaps, autocmds, and multi-PC sync/doctor commands
require("config.keymaps")
require("config.autocmds")
require("config.sync").setup()
