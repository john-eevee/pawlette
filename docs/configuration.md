# Configuration

The checkout’s `config/` directory holds the editable IDE preferences, Zellij settings, and workspace layout. Setup symlinks these files individually into `${XDG_CONFIG_HOME:-$HOME/.config}/pawlette/`. Edit `config/ide.toml` in the checkout to change the editor, applications, or conventional task names. Setup preserves existing XDG files and symlinks, including preference files copied by an earlier version. To adopt the symlink for an existing file, move that file aside, apply any edits you want to keep to the matching file in the checkout, and rerun setup. Commands take shell-style quoting for arguments and are executed directly.

```toml
[editor]
command = "nvim"

[tasks]
run = "dev"

[projects."/home/alex/projects/example".applications]
database = "sqlit --connection Example"
http = "atac --directory requests"
```

Pawlette starts Neovim with `NVIM_APPNAME=pawlette/nvim`, so it uses the profile linked from `config/nvim/init.lua`. Your regular `nvim` session still uses its own profile. Set `[editor].command` to another terminal editor to use that editor instead. `ide edit path/to/file` opens a file with the selected editor, including when Yazi’s default opener calls it.

### Neovim

The status line shows `[+]` when the current buffer has unsaved changes.

Run `mise run parsers` after setup. This installs the TypeScript, TSX, JavaScript, Rust, TOML, Dart, and YAML parsers for the Pawlette profile. Parser installation needs a C compiler and network access.

| Keys | Action |
| --- | --- |
| Space, f, f | Find files |
| Space, f, g | Search project contents |
| Space, f, y | Browse with Yazi |
| Space, b, b | Switch buffers |
| Space, p, c | Find Neovim commands |
| Space, p, k | Find keymaps |
| Space, p, r | Browse registers |
| Space, p, p | Browse and launch available pickers |
| Space, l | Show language actions |
| g, d | Go to definition when a language server is attached |

Setup installs Yazi along with the other bundled applications. The Neovim shortcut opens a floating browser at the current file. If Neovim asks you to acknowledge plugin installation messages on the first launch, press Enter to continue. Press Enter on a file to open it in the same Neovim session.

Neovim uses vtsls for TypeScript and JavaScript. It prefers the workspace TypeScript SDK when available and includes a fallback. For Rust, install the component in the project’s active toolchain with `rustup component add rust-analyzer`. Neovim starts Dart analysis with `mise x -C <Dart project root> -- dart language-server --protocol=lsp`. Mise resolves the Flutter or Dart SDK from that directory’s configuration, even when Neovim is open at a monorepo root. Keep running Flutter tenant and flavor tasks from Pawlette’s mise picker.

Project override keys are canonical paths and live in the same user-owned configuration. Supported application keys are `git`, `database`, `http`, `files`, `containers`, and `codex`. Supported conventional task keys are `build`, `run`, `dev`, `test`, `check`, `format`, and `lint`. A project can supply any task names through mise. Use the palette for tasks beyond the conventions.

Set `[applications].codex` to change the launch command. For example, use `codex resume --last` if you want newly opened panes to resume the latest conversation for the current project. Ctrl+B, then 7 focuses an existing pane while it is open. [Codex CLI commands](https://developers.openai.com/codex/cli/reference/)

The default ATAC command uses a project-local `.atac/` directory when present, and ATAC's normal default otherwise. ATAC supports collection and environment files. Keep secret values out of versioned files. Save database connections through sqlit and use a connection name in the project override. sqlit uses the OS keyring for credentials where available, and adapters can require additional drivers. [ATAC](https://github.com/Julien-cpsn/ATAC) · [sqlit](https://github.com/Maxteabag/sqlit)

The project registry and resolved tool paths live in `${XDG_STATE_HOME:-$HOME/.local/state}/pawlette/`. Zellij manages its own session state. Edit `config/zellij/config.kdl` and `config/zellij/minimal.kdl` in the checkout for Zellij changes. Keep the `@IDE@` and `@LAYOUT_DIR@` tokens in the templates. The IDE renders the path-specific Zellij configuration in its XDG state directory. Existing sessions can retain their original layout. User-level Zellij configuration is handled independently by ordinary Zellij invocations.

Panes start in the project root using `mise exec`. The shell keeps its normal startup files. Use mise activation in those files if you want automatic toolchain changes as you `cd` within the shell. The IDE respects mise trust and never changes project trust settings. Use `mise exec -- <tool>` from this checkout to run a base tool independently, or `mise exec <tool>@<version> -- <tool>` from another directory.

Pawlette uses Catppuccin Mocha for Zellij, Neovim, Lazygit, and the project and task pickers. Setup links Mocha themes for Yazi, Lazydocker, btop, and fish when their target files do not exist. Pawlette selects Mocha for sqlit, ATAC, Codex syntax highlighting, and fish shells it launches. Existing application configuration files are preserved. To select a different theme, change the `theme` line in your Zellij config. Set `NO_COLOR=1` to skip the custom colors and heart cursor in the project picker.

For Ghostty, add `config-file = /path/to/terminal-ide/config/ghostty/mocha.conf` to its configuration, replacing any existing theme selection. Reload Ghostty to apply the theme.

Setup links `config/mise/pawlette.toml` into mise’s global `conf.d` directory. It provides versions for the bundled applications outside the checkout. Your main global config and project configs take precedence. Activate mise or put its shims on your shell PATH. Setup keeps an existing file at the fragment path.
