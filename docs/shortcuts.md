# Shortcuts

| Shortcut | Action |
| --- | --- |
| Alt+1 | Focus the editor |
| Alt+2 | Open or focus Lazygit |
| Alt+3 | Open or focus the database client |
| Alt+4 | Open or focus the HTTP client |
| Alt+5 | Open or focus the file manager |
| Alt+6 | Open or focus the container client |
| Alt+7 | Open or focus Codex in the project root |
| Alt+Shift+P | Browse task runs and preview output |
| Alt+P | Pick a mise task |
| Alt+O | Pick or open a project |
| Alt+T | Open a floating shell |
| Alt+B | Run the configured build task |
| Alt+R | Run the configured run task |
| Alt+? | Show shortcut help |

Use Ctrl+G to pass keys through to the focused application. Press Ctrl+G again to restore Zellij bindings. Alt+M enters Zellij pane mode. Ctrl+P goes to the focused app, such as Fresh’s command palette. Ctrl+O enters session mode, where d detaches and w opens Zellij's session manager. Run `ide keys` to print the bindings if your terminal intercepts Alt combinations.

## Zellij modes

Press the mode shortcut, then the action key.

| Mode | Common actions |
| --- | --- |
| Alt+M | Arrow keys focus a pane, d/r split down/right, w toggles floating panes, f toggles fullscreen, x closes the focused pane |
| Ctrl+T | Arrow keys switch tabs, n opens a tab, r renames it, x closes it |
| Ctrl+N | Arrow keys resize the focused pane, +/− grow or shrink it |
| Ctrl+H | Arrow keys move the focused pane |
| Ctrl+O | d detaches, w opens the session manager, Tab switches back |
| Ctrl+S | s searches the pane output, e opens scrollback in an editor |

In scrollback search, press Enter to accept the query, n or p to jump between matches, and Ctrl+C to return to live output.
