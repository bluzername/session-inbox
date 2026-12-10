---
name: session-inbox
description: Set up, check or troubleshoot Session Inbox, the menu-bar inbox of Claude desktop Code sessions waiting for the user. Use when the user invokes /session-inbox, asks to set up or install Session Inbox, asks why a session is or isn't showing in it, or asks to add it to login items, use SwiftBar instead, or remove it.
---

# Session Inbox

The plugin's hooks write one JSON file per session to `~/.claude/attention/sessions/` (status `working`, `background`, `waiting`, `needs_approval` or `error`; `background` means the turn ended but a background job Claude started is still running, so it shows under Working). The **Session Inbox app** (a Claude artifact installed as a Mac app) reads that folder and shows the waiting sessions in the menu bar and its window. Clicking a row opens that session in Claude.


Mac only. It depends on undocumented Claude internals (`claude://` routes, the desktop app's session records), so a Claude update can break it.

## Setup: run these checks in order, fix what fails, then report

1. **Python.** Run `python3 --version`. It needs 3.9 or newer. On macOS, `/usr/bin/python3` exists only once the Command Line Tools are installed. If it's missing, tell the user to run `xcode-select --install` themselves (it opens a system installer) or `brew install python`. Until then the hooks do nothing (they never block a session).
2. **Hooks are firing.** The user has just sent you a prompt, so this session should already have a file. Check `ls -t ~/.claude/attention/sessions/ | head` and `grep -l "$CLAUDE_SESSION_ID" ~/.claude/attention/sessions/*.json` if that variable is set; otherwise look for a file whose `cwd` is this project, modified in the last minute. If there is none: confirm the plugin is enabled (`claude plugin list`) and that `python3 -I -S <plugin>/bin/attn-hook < /dev/null; echo $?` prints `0`.
3. **Old manual install.** If `~/.claude/settings.json` has a hook command containing `/.claude/attention/attn-hook`, it's a leftover from before the plugin existed, and events now run twice. Offer to remove it with the plugin's `uninstall.sh` (it backs up `settings.json` and removes only those entries; it does not touch `~/.claude/attention`).
4. **The app.** Tell the user to:
   1. Open the Session Inbox artifact link in the Claude desktop app.
   2. Choose **Install as app** (the button on the page, or Share → Install as app).
   3. Open **Session Inbox** from `~/Applications/Claude Apps/` and click **Allow access**, then approve full access, the menu bar item, notifications and shortcuts.

   If the app says full access is **unavailable**, their claude.ai organization has "Allow artifact apps full access to the computer" turned off. An org admin must enable it. Meanwhile, offer SwiftBar (below).
5. **Optional: start at login.** Only on the user's yes (it changes a system setting), add Claude and the app as Login Items:
   ```bash
   osascript -e 'tell application "System Events" to make login item at end with properties {path:"/Applications/Claude.app", hidden:false}'
   ```
   ```bash
   osascript -e 'tell application "System Events" to make login item at end with properties {path:(POSIX path of (path to home folder)) & "Applications/Claude Apps/Session Inbox.app", hidden:false}'
   ```
   Check first with `osascript -e 'tell application "System Events" to get the name of every login item'` so nothing is added twice.

Finish by saying what works and what the user still has to click.

## Using it

- Menu bar: the count of sessions waiting. The icon turns red when one needs approval. Click a row to open the session.
- ⌥⌘J shows the window. ⌥⌘K, from any app, opens the next session in "Waiting for you"; press it again to step down the list. The session open in Claude is highlighted with a "Viewing" tag.
- Notifications arrive after a session has waited 20 s (configurable in the app's Settings).
- Rows hide themselves after 12 h of waiting (configurable), when the session is archived in Claude, or when the user clicks **Done**. **Later** parks a row in the Later list (no count, no notifications, no expiry). Both marks hold until the session does something new, and live in the app's local storage on that Mac.
- When a new version of the app is published, the app shows "This app has a new version". Click **Reload**.

## Troubleshooting

- **A session is missing.** Look at its file: `jq '{status, since, title, desktop_id, ended}' ~/.claude/attention/sessions/<id>.json`. `working` means Claude is still busy; `background` means a background job is still running (see the `background` field) and Claude will wake when it finishes. `waiting` older than the hide-after time is hidden on purpose. No file means the hooks didn't run in that session (check step 2).
- **Clicking a row opens the sessions list, not the session.** The file has no `desktop_id` (a terminal session, or the desktop's session records have changed format). Terminal sessions copy a `claude --resume` command instead.
- **Record raw hook events** to see what Claude sends: `touch ~/.claude/attention/debug`, reproduce, read `~/.claude/attention/debug.log`, then `rm ~/.claude/attention/debug ~/.claude/attention/debug.log` (it contains prompts).
- **The app's Settings and diagnostics** section shows the watcher, hook, menu bar, shortcut and permission states.

## SwiftBar instead of the app

For anyone who can't or won't use the app (no full-access policy, or prefers SwiftBar). Installing needs the user's yes: it downloads the `swiftbar` Homebrew cask.
```bash
brew install --cask swiftbar
```
Then link the plugin's `swiftbar/attn.2s.py` into SwiftBar's plugin folder and start it (use the plugin's real path for `<plugin>`):
```bash
P="$HOME/Library/Application Support/SwiftBar/Plugins"; mkdir -p "$P" && ln -sf "<plugin>/swiftbar/attn.2s.py" "$P/attn.2s.py" && defaults write com.ameba.SwiftBar PluginDirectory "$P" && open -a SwiftBar
```
No notifications or hotkeys in this mode.

## Removing it

1. Uninstall the plugin (`claude plugin uninstall session-inbox`, or from the plugin manager).
2. Delete `~/Applications/Claude Apps/Session Inbox.app` and its Login Item.
3. Optionally `rm -rf ~/.claude/attention`.

## Rules

- Never print the contents of state files or `debug.log` beyond what the user needs: they contain prompts and Claude's replies.
- Don't edit `~/.claude/settings.json` except through `uninstall.sh` on the user's yes.
