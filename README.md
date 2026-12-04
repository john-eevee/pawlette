# Pawlette

A Strawberry Milk terminal workspace for your editor, project tasks, and everyday tools. Run `ide .` to open the current project in a Zellij session with Neovim and a shell. Run `ide` on its own to pick up a recent project.

## Quick start

Use Python 3.11+, Git, and mise 2026.11.0 or newer. The pinned toolchain and terminal smoke tests have been verified on Linux x86-64. [Install mise](https://mise.jdx.dev/installing-mise.html)

```sh
git clone https://github.com/john-eevee/pawlette.git
cd pawlette
mise install
mise run setup
mise run parsers
ide ~/projects/my-project
```

If mise asks you to trust the checkout, review `mise.toml`, then run `mise trust` here and retry. Setup links `ide` into `~/.local/bin` by default. If your shell can’t find it, add that directory to `PATH`. To choose another directory, run setup with `IDE_BIN_DIR=/absolute/path`. Keep the checkout at a stable path because the launcher and configuration link back to it.

Setup installs Zellij, Neovim, Lazygit, fzf, ripgrep, fd, zoxide, btop, sqlit, ATAC, Yazi and Lazydocker. It links a global mise configuration fragment so these commands can be used outside Pawlette. Your global and project mise configuration takes precedence. Ensure mise is activated in your shell or its shims are on PATH.

| Install | Opens |
| --- | --- |
| `mise run extras` | Refresh sqlit, ATAC, Yazi, and Lazydocker |
| `mise run codex` | The pinned Codex CLI with Ctrl+B → 7, using your account and approval settings. Pawlette can also use an existing CLI. |

Docker is only needed for the Lazydocker pane. For Codex authentication, run `codex login` in a shell.

## Inside a workspace

Press **Ctrl+B** as a leader, release it, then press the key after the arrow. Outside Pawlette’s modes, ordinary shortcuts go to your editor or shell.

| Shortcut | Action |
| --- | --- |
| **Ctrl+B → 1** | Return to Neovim and hide floating panes |
| **Ctrl+B → 2** | Open Lazygit |
| **Ctrl+B → p** | Pick a mise task |
| **Ctrl+B → Shift+P** | Find a running or finished task and preview its output |
| **Ctrl+B → o** | Switch projects |
| **Ctrl+B → t** | Open a floating shell |
| **Ctrl+B → ?** | Show all shortcuts |

The first time you open a directory, Pawlette adds it to the recent-project picker. Use `ide list` to see saved paths and session status. Use `ide rename <project> <name>` to change a display name or `ide remove <project>` to forget a registry entry. Both commands accept a path, an unambiguous display name, or the Zellij session name.

Press **Ctrl+B**, then **d** to detach and leave the session running. Open the project again with `ide` to reattach. If you reattach on a shell tab, press **Ctrl+B**, then **1**, or run `ide .` from the project root to focus the editor. After restoring an exited session, press **Enter** in a pane marked “Waiting to run” to restart its command. [Full shortcut list](docs/shortcuts.md) · [Zellij session resurrection](https://zellij.dev/documentation/session-resurrection.html)

## Run tasks and find their logs

1. Press **Ctrl+B → p**, choose a task from the project’s mise configuration, and enter its arguments if needed. Configured monorepo tasks and applicable global tasks appear in the same picker.
2. Press **Ctrl+B → 1** to return to the editor while a floating task keeps running.
3. Press **Ctrl+B → Shift+P** to preview available task logs. **Enter** jumps to the pane, **Ctrl+R** reruns a finished task with the same arguments, and **Esc** closes the picker.
4. In a task pane, press **Ctrl+B**, then **s**, then **s** to search the retained output. Type your query, press **Enter**, and use **n** or **p** to jump between matches.

Use `ide task` when you know the task name. The default pane floats. Use `split` to keep output visible or `background` to open a split without moving focus. Outside Zellij, tasks run in the current terminal.

```sh
ide task --mode split test
ide task --mode background dev
ide task run --port 8080
ide task '//apps/frontend:build'
```

These examples use task names and arguments supplied by the project. For a monorepo, configure its child task roots in mise. [Task arguments](https://mise.jdx.dev/tasks/task-arguments) · [Monorepo tasks](https://mise.jdx.dev/tasks/monorepo.html)

## Configure and maintain Pawlette

Edit the files in `config/` to change the editor, app commands, layout, or theme. Setup links those files into Pawlette’s XDG config directory and preserves existing files. [Configuration guide](docs/configuration.md) · [Tool choices](docs/tool-choices.md)

| Command | What it does |
| --- | --- |
| `ide doctor` | Check tools, configuration, and launcher discovery |
| `mise run update` | Install the pinned core tools and refresh launcher paths after a checkout update |
| `mise run uninstall` | Remove the launcher symlink owned by this checkout |
| `mise run test` | Run isolated launcher tests |
| `mise run smoke` | Exercise Zellij and mise in a Linux pseudoterminal |

Run repository tasks from the Pawlette checkout. Repeat `mise run extras` or `mise run codex` to refresh optional tools. The Linux smoke test uses `setsid` and procfs. Set `IDE_SMOKE_EXTRAS=1` to include the SQLite and loopback HTTP checks.
