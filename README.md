# Pawlette

Pawlette brings your editor, tasks, and terminal tools together. Open a project with `ide`. Zellij keeps each project in its own session, mise supplies project tools and tasks, and your editor and terminal applications run in independent panes.

## Install

Use Linux, Python 3.11+, Git and [mise](https://mise.jdx.dev/installing-mise.html) 2026.11.0 or newer. Clone this repository and keep the checkout at a stable path, since the installer links the launcher to it.

```sh
git clone <repository-url> pawlette
cd pawlette
mise install
mise run setup
ide ~/projects/my-project
```

If your shell cannot find `ide`, add the absolute launcher directory printed by setup (normally `~/.local/bin`) to your shell's PATH. Use `IDE_BIN_DIR=/absolute/path` to choose a different directory. If mise asks you to trust this repository, inspect its configuration and run `mise trust` here before retrying.

Setup symlinks the editable files in `config/` into the IDE’s XDG config directory and preserves files already there. See [configuration](docs/configuration.md) for migrating a previously copied file.

The base install includes Zellij, Fresh, Lazygit, fzf, ripgrep, fd, zoxide and btop. For database, HTTP, file and container panes, also run `mise run extras`. It installs sqlit, ATAC, Yazi and Lazydocker. Docker is needed only for managing Docker containers.

Run `ide doctor` from any directory or `mise run doctor` from the checkout. The bundled lockfile records the Linux x86-64 downloads and checksums. After updating the checkout, run `mise run update` to install its selected core versions and refresh their paths. Repeat `mise run extras` for optional versions. `mise run uninstall` unlinks the launcher owned by this checkout. Keep the checkout available if you still need to use or resurrect its sessions.

## Projects

- `ide .` or `ide /path/to/project` opens or resumes a workspace.
- `ide` opens a fuzzy picker ordered by most recently opened. Choose **Open a new directory…** to register another project. It accepts an absolute path, a path relative to the launch directory, or a path starting with `~`.
- `ide list` shows full paths and workspace status. Identical directory names get distinct sessions.
- `ide rename <project> <name>` changes the display name. `ide remove <project>` forgets the registry entry. Either command accepts a path, an unambiguous display name, or the Zellij session name. To register a moved project, remove its old path and open the new one.

Use Alt+O to switch from inside the workspace or Ctrl+O then d to detach. Zellij can reconnect to a running session after the terminal closes. Its resurrection restores saved pane structure when available and can prompt before restarting commands. Running processes and unsaved editor buffers depend on the Zellij server and editor respectively. [Zellij session resurrection](https://zellij.dev/documentation/session-resurrection.html)

## Workspace

The editor fills most of the screen, with a shell below it. Alt+? opens shortcut help. Alt+2 through Alt+6 open Git, database, HTTP, files and containers. Alt+7 opens Codex. Alt+T opens another shell. See [all shortcuts](docs/shortcuts.md) and [configuration examples](docs/configuration.md).

Codex uses your installed CLI, account, and approval settings. If the CLI is unavailable, run `mise run codex` to install the pinned version, then open it with Alt+7 or `ide app codex`. Use `codex login` in a shell if needed.

Use Alt+P to search the current project's mise tasks, configured monorepo tasks, and applicable global tasks. The picker shows task descriptions and a detail preview. Select a task and enter its arguments or press Enter to run it without arguments. Esc cancels selection. Ctrl+D cancels the argument prompt.

```sh
ide task build
ide task --mode split test
ide task --mode background dev
ide task run --port 8080
ide tasks --mode background
```

The default task pane floats. A split stays visible beside your work, and background mode opens a split without taking focus. Zellij keeps task output and exit status until you close the pane. Outside Zellij, tasks run in the current terminal. Use the project's normal mise configuration, and follow mise's trust prompts when opening unfamiliar projects. [Mise task discovery](https://mise.jdx.dev/tasks/task-discovery.html) · [Mise task arguments](https://mise.jdx.dev/tasks/task-arguments)

Press Alt+Shift+P, or run `ide runs` in a workspace, to filter its task panes and preview their recent output. Enter focuses the selected pane. Ctrl+R reruns a finished task with its original arguments. Esc closes the panel while tasks continue running. In a focused task pane, press Ctrl+S, then s to search the full retained scrollback. Use n and p to jump between matches.

## Development and verification

Run `mise run test` for isolated launcher tests and `mise run smoke` for the Linux pseudoterminal test with real Zellij and mise. The smoke test needs `setsid` and Linux procfs to keep test sockets isolated. Use `IDE_SMOKE_EXTRAS=1 mise run smoke` to include optional client checks with temporary SQLite and loopback HTTP fixtures. Linux x86-64 is the verified platform. Other Unix platforms depend on upstream binary availability and equivalent terminal behavior.

See [tool choices](docs/tool-choices.md) for upstream references and installation decisions.
