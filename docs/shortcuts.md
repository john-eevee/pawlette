# Shortcuts

Press **Ctrl+B**, release it, then press the next key. Ordinary shortcuts go to the focused app. Press Ctrl+B twice to send one Ctrl+B to that app, or Esc to cancel the leader.

| Key after Ctrl+B | Action |
| --- | --- |
| 1 | Focus the editor |
| 2 | Open or focus Lazygit |
| 3 | Open or focus the database client |
| 4 | Open or focus the HTTP client |
| 5 | Open or focus the file manager |
| 6 | Open or focus the container client |
| 7 | Open or focus Codex |
| p | Pick a mise task |
| Shift+P | Browse task runs and preview output |
| o | Pick or open a project |
| t | Open a floating shell |
| b | Run the configured build task |
| r | Run the configured run task |
| d | Detach from the session |
| ? | Show shortcut help |

The tab bar shows open tabs. Zellij shows its next keys in a corner when you press Ctrl+B or enter a mode. Press Ctrl+B, then ? for the full Pawlette list, or run `ide keys` from a shell.

## Zellij modes

Press Ctrl+B, then the mode key below, then an action. Press Esc to leave the mode.

| Mode key | Common actions |
| --- | --- |
| m | Arrows focus a pane, d/r split down/right, w toggles floating panes, f toggles fullscreen, x closes the focused pane |
| Shift+T | Arrows switch tabs, n opens a tab, r renames it, x closes it |
| Shift+N | Arrow keys resize the focused pane, +/− grow or shrink it |
| Shift+M | Arrow keys move the focused pane |
| Shift+O | d detaches, w opens the session manager, i opens the session card, Tab switches back |
| s or [ | s searches the pane output, e opens scrollback in an editor |

In scrollback search, press Enter to accept the query, n or p to jump between matches, and Ctrl+C to return to live output.

Press **Ctrl+B**, then **a** to pick an application and open it in a new tab. Existing application panes are focused. Terminals open a new tab. You can also run `ide apps` inside a workspace.
