# Tool choices

| Responsibility | Decision |
| --- | --- |
| Toolchains and tasks | [mise](https://mise.jdx.dev/) provides versions, trust, environment, task discovery and execution. |
| Workspace | [Zellij](https://zellij.dev/documentation/cli-actions.html) supports session switching, restoration and stable pane IDs through its CLI. tmux would require a separate adapter. |
| Project picker | [zjsh](https://github.com/tassis/zjsh) combines configured projects, sessions and optional zoxide paths. The IDE needs an explicit registry that updates on open and supports rename and remove, so a small registry and fzf handle that workflow. |
| Editor | [Neovim](https://github.com/neovim/neovim) runs with an isolated Pawlette profile. Other terminal editors can use the same editor setting. |
| Git | [Lazygit](https://github.com/jesseduffield/lazygit) opens at the project root and works independently. |
| Database | [sqlit](https://github.com/Maxteabag/sqlit) has a saved-connection TUI and a CLI. It lists PostgreSQL, MySQL, MariaDB, SQLite, SQL Server, Oracle and Firebird support. Driver and server setup vary by adapter. Harlequin and usql are replaceable commands if preferred. |
| HTTP | [ATAC](https://github.com/Julien-cpsn/ATAC) provides a keyboard-driven TUI, JSON/YAML collections, environment variables and a project directory flag. [Posting](https://github.com/darrenburns/posting) also supports persistent collections and layered environments. ATAC's downloadable binary and directory flag fit this setup. |
| Files and containers | [Yazi](https://github.com/sxyazi/yazi) provides file navigation and a standard editor opener. [Lazydocker](https://github.com/jesseduffield/lazydocker) provides an optional Docker UI. |
| Task palette | [Tuisage](https://github.com/mgood/tuisage) has fuzzy filtering, structured arguments and an embedded execution terminal. [Mise's native picker](https://mise.jdx.dev/cli/tasks/run.html) may run a project default directly. The shared [fzf](https://github.com/junegunn/fzf) picker hands the selected task to a separate Zellij pane, allowing the picker to close while the task continues. |
| Search, navigation and monitoring | [ripgrep](https://github.com/BurntSushi/ripgrep), [fd](https://github.com/sharkdp/fd), [zoxide](https://github.com/ajeetdsouza/zoxide) and [btop](https://github.com/aristocratos/btop) provide standalone text search, file search, directory jumping and process monitoring. Directory history stays independent of the registry. |

Pawlette uses Zellij’s built-in [compact bar](https://zellij.dev/documentation/compact-bar-alias.html) to provide [corner mode hints](https://zellij.dev/documentation/options.html#mode_hints_when_bars_hidden). The compact bar stays hidden while a single tab bar remains visible. Ctrl+B, then ? opens the full shortcut list.
