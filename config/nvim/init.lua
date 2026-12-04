vim.g.mapleader = " "
vim.opt.number = true
vim.opt.signcolumn = "yes"
vim.opt.laststatus = 3
vim.opt.statusline = "%f %m%r%= %l,%c %P"
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.autocomplete = true

vim.opt.termguicolors = true

vim.pack.add({
    { src = "https://github.com/catppuccin/nvim", name = "catppuccin", version = "cb5665990a797b102715188e73c44c3931b3b42e" },
    { src = "https://github.com/nvim-mini/mini.pick", version = "da1e0a2ffc88e25a69261624668f11b48268146b" },
    { src = "https://github.com/nvim-mini/mini.extra", version = "4384356a18a230de6f4c930a8fc720085c3fa0df" },
    { src = "https://github.com/folke/which-key.nvim", version = "3aab2147e74890957785941f0c1ad87d0a44c15a" },
    { src = "https://github.com/lewis6991/gitsigns.nvim", version = "68ba77c0a12f4b9527fa74fb6be9a34358a88bf3" },
    { src = "https://github.com/neovim/nvim-lspconfig", version = "06aa01dd2fbc5ae0b0da17789c04d1a2c793e731" },
    { src = "https://github.com/nvim-treesitter/nvim-treesitter", version = "d3b72927d068ca6d30a7e2abf2eea660a14414a9" },
}, { confirm = false })

vim.cmd.colorscheme("catppuccin-mocha")

local pick = require("mini.pick")
pick.setup()
local extra = require("mini.extra")
extra.setup()

pick.registry.registry = function()
    local names = vim.tbl_filter(function(name)
        return name ~= "registry"
    end, vim.tbl_keys(pick.registry))
    table.sort(names)
    local selected = pick.start({
        source = { items = names, name = "Picker registry", choose = function() end },
    })
    if selected then
        pick.registry[selected]()
    end
end
local which_key = require("which-key")
which_key.setup({ icons = { mappings = false } })
which_key.add({
    { "<leader>p", group = "Pickers" },
    { "<leader>f", group = "Find" },
    { "<leader>b", group = "Buffers" },
    { "<leader>l", group = "Language" },
    { "<leader>g", group = "Git" },
})

local map = vim.keymap.set
map("n", "<leader>pc", extra.pickers.commands, { desc = "Pick a command" })
map("n", "<leader>pk", extra.pickers.keymaps, { desc = "Pick a keymap" })
map("n", "<leader>pr", extra.pickers.registers, { desc = "Pick a register" })
map("n", "<leader>pp", pick.registry.registry, { desc = "Browse all pickers" })
map("n", "<leader>ff", pick.builtin.files, { desc = "Find files" })
map("n", "<leader>fg", pick.builtin.grep_live, { desc = "Search project contents" })
local yazi_bin = vim.env.PAWLETTE_YAZI_BIN_DIR
if yazi_bin and yazi_bin ~= "" then
    vim.env.PATH = yazi_bin .. ":" .. vim.env.PATH
end

local yazi
map("n", "<leader>fy", function()
    if vim.fn.executable("yazi") == 0 or vim.fn.executable("ya") == 0 then
        vim.notify("Yazi is unavailable. Run mise run extras from the Pawlette checkout.", vim.log.levels.WARN)
        return
    end
    if not yazi then
        vim.pack.add({
            { src = "https://github.com/nvim-lua/plenary.nvim", version = "74b06c6c75e4eeb3108ec01852001636d85a932b" },
            { src = "https://github.com/mikavilpas/yazi.nvim", version = "edb8d0563690b931fb9c3dfdee9d15c6b7a607a7" },
        }, { confirm = false })
        local plugin = require("yazi")
        plugin.setup({ open_for_directories = false })
        yazi = plugin
    end
    yazi.yazi()
end, { desc = "Browse with Yazi" })
map("n", "<leader>bb", pick.builtin.buffers, { desc = "Switch buffer" })
map("n", "<leader>ld", vim.diagnostic.open_float, { desc = "Show line diagnostics" })

local git = require("gitsigns")
git.setup({
    on_attach = function(buffer)
        map("n", "<leader>gp", git.preview_hunk, { buffer = buffer, desc = "Preview Git hunk" })
        map("n", "<leader>gs", git.stage_hunk, { buffer = buffer, desc = "Stage Git hunk" })
    end,
})

local parsers = { "javascript", "typescript", "tsx", "rust", "toml", "dart", "yaml" }
vim.api.nvim_create_user_command("PawletteInstallParsers", function()
    require("nvim-treesitter").install(parsers):wait(300000)
    for _, parser in ipairs(parsers) do
        vim.treesitter.get_string_parser("", parser):parse()
    end
end, { desc = "Install Pawlette's language parsers" })
vim.api.nvim_create_autocmd("FileType", {
    pattern = { "javascript", "javascriptreact", "typescript", "typescriptreact", "rust", "toml", "dart", "yaml" },
    callback = function(event)
        local lang = vim.treesitter.language.get_lang(vim.bo[event.buf].filetype)
        if lang and #vim.api.nvim_get_runtime_file("parser/" .. lang .. ".*", false) > 0 then
            vim.treesitter.start(event.buf, lang)
        end
    end,
})

vim.lsp.config("vtsls", {
    settings = { vtsls = { autoUseWorkspaceTsdk = true } },
})
vim.lsp.config("dartls", {
    cmd = function(dispatchers, config)
        local root = config.root_dir or vim.uv.cwd()
        return vim.lsp.rpc.start({
            "mise", "x", "-C", root, "--", "dart", "language-server", "--protocol=lsp",
        }, dispatchers, { cwd = root, env = config.cmd_env, detached = config.detached })
    end,
})
for server, executable in pairs({ vtsls = "vtsls", rust_analyzer = "rust-analyzer", dartls = "mise" }) do
    if vim.fn.executable(executable) == 1 then
        vim.lsp.enable(server)
    end
end

vim.api.nvim_create_autocmd("LspAttach", {
    callback = function(event)
        local client = vim.lsp.get_client_by_id(event.data.client_id)
        if client and client:supports_method("textDocument/completion", event.buf) then
            vim.lsp.completion.enable(true, client.id, event.buf, { autotrigger = true })
        end
        map("n", "gd", vim.lsp.buf.definition, { buffer = event.buf, desc = "Go to definition" })
        map("n", "<leader>lr", vim.lsp.buf.rename, { buffer = event.buf, desc = "Rename symbol" })
        map("n", "<leader>la", vim.lsp.buf.code_action, { buffer = event.buf, desc = "Code actions" })
    end,
})

vim.api.nvim_set_hl(0, "StatusLine", { fg = "#f4eaf8", bg = "#3d3049" })
vim.api.nvim_set_hl(0, "Visual", { fg = "#fff5ff", bg = "#584365" })
