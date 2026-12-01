# Configuration

The checkout’s `config/` directory holds the editable IDE preferences, Zellij settings, and workspace layout. Setup symlinks these files individually into `${XDG_CONFIG_HOME:-$HOME/.config}/terminal-ide/`. Edit `config/ide.toml` in the checkout to change the editor, applications, or conventional task names. Setup preserves existing XDG files and symlinks, including preference files copied by an earlier version. To adopt the symlink for an existing file, move that file aside, apply any edits you want to keep to the matching file in the checkout, and rerun setup. Commands take shell-style quoting for arguments and are executed directly.

```toml
[editor]
command = "fresh"

[tasks]
run = "dev"

[projects."/home/alex/projects/example".applications]
database = "sqlit --connection Example"
http = "atac --directory requests"
```

Fresh is the default and is installed through mise. To use Neovim, install it, make `nvim` available on PATH, and set `[editor].command` to `"nvim"`. Any terminal editor that accepts paths as positional arguments can be used. The initial editor opens in the project's directory. `ide edit path/to/file` launches your selected editor with the file. Yazi's default editor opener calls `ide edit` through `EDITOR`. A custom Yazi opener can use its own command. [Fresh installation and usage](https://github.com/sinelaw/fresh)

Project override keys are canonical paths and live in the same user-owned configuration. Supported application keys are `git`, `database`, `http`, `files`, `containers`, and `codex`. Supported conventional task keys are `build`, `run`, `dev`, `test`, `check`, `format`, and `lint`. A project can supply any task names through mise. Use the palette for tasks beyond the conventions.

Set `[applications].codex` to change the launch command. For example, use `codex resume --last` if you want newly opened panes to resume the latest conversation for the current project. Alt+7 focuses an existing pane while it is open. [Codex CLI commands](https://developers.openai.com/codex/cli/reference/)

The default ATAC command uses a project-local `.atac/` directory when present, and ATAC's normal default otherwise. ATAC supports collection and environment files. Keep secret values out of versioned files. Save database connections through sqlit and use a connection name in the project override. sqlit uses the OS keyring for credentials where available, and adapters can require additional drivers. [ATAC](https://github.com/Julien-cpsn/ATAC) · [sqlit](https://github.com/Maxteabag/sqlit)

The project registry and resolved tool paths live in `${XDG_STATE_HOME:-$HOME/.local/state}/terminal-ide/`. Zellij manages its own session state. Edit `config/zellij/config.kdl` and `config/zellij/minimal.kdl` in the checkout for Zellij changes. Keep the `@IDE@` and `@LAYOUT_DIR@` tokens in the templates. The IDE renders the path-specific Zellij configuration in its XDG state directory. Existing sessions can retain their original layout. User-level Zellij configuration is handled independently by ordinary Zellij invocations.

Panes start in the project root using `mise exec`. The shell keeps its normal startup files. Use mise activation in those files if you want automatic toolchain changes as you `cd` within the shell. The IDE respects mise trust and never changes project trust settings. Use `mise exec -- <tool>` from this checkout to run a base tool independently, or `mise exec <tool>@<version> -- <tool>` from another directory.

The bundled Strawberry Milk Zellij theme uses a dark plum background with pastel accents. To select a different theme, change the `theme` line in your Zellij config. Set `NO_COLOR=1` to skip the custom colors and heart cursor in the project picker.
