# Session Inbox

See which Claude Code sessions in the Claude desktop app are waiting for you, and jump to one with a click. Mac only.

<p align="center"><img src="docs/demo.gif" width="440" alt="Session Inbox: sessions move from Working to Waiting for you, approval requests go to the top, ⌥⌘K steps through waiting sessions, Later and Done clear rows"></p>

| Waiting for you | ⌥⌘K from any app | Later list |
|---|---|---|
| <img src="docs/inbox.png" alt="Inbox with an approval request on top and three waiting sessions"> | <img src="docs/hotkey.png" alt="The session in view is marked Viewing"> | <img src="docs/later.png" alt="A session parked in the Later list"> |

All sessions in these images are made up (see Demo mode below).

```
desktop Code sessions ──plugin hooks──▶ bin/attn-hook ──▶ ~/.claude/attention/sessions/<id>.json ──▶ Session Inbox app (menu bar)
                                                                                              └──▶ SwiftBar plugin (fallback)
```

This repo is a Claude Code plugin (`session-inbox`) and its own plugin marketplace.

| Path | What it is |
|---|---|
| `.claude-plugin/` | Plugin manifest and marketplace |
| `hooks/hooks.json` | Registers `bin/attn-hook` for the 8 events it tracks |
| `bin/attn-hook` | Hook script: stdlib Python 3.9+, no network, ~40 ms per event, always exits 0 |
| `skills/session-inbox/` | `/session-inbox`: guided setup, checks and troubleshooting |
| `bin/todo` | The to-do list: the only writer of `~/.claude/attention/todos/`. Stdlib Python, no network |
| `skills/todo/` | `/todo`: show, add, finish and postpone to-do items from any session |
| `session-inbox.html` | Source of the Session Inbox app. `/session-inbox` publishes it as a private artifact in your own claude.ai account |
| `swiftbar/attn.2s.py` | Optional SwiftBar plugin reading the same folder |
| `uninstall.sh` | Removes the pre-plugin manual hook from `~/.claude/settings.json` |
| `FINDINGS.md` | What was verified, and how |

## Setup (about 2 minutes)

You need macOS, the Claude desktop app, and Python 3.9 or newer (`/usr/bin/python3` comes with the Xcode Command Line Tools).

1. **Install the plugin.** In any Claude Code session:
   ```
   /plugin install session-inbox --marketplace bluzername/session-inbox
   ```
   On Claude Code older than 2.1.275, use two steps: `/plugin marketplace add bluzername/session-inbox`, then `/plugin install session-inbox@session-inbox`.
   Sessions you start (or resume) after this are tracked. Already-running sessions are picked up the next time their process restarts.
2. **Run `/session-inbox`** in a new Code session in the Claude desktop app. Claude checks Python and the hooks, then publishes the app from `session-inbox.html` as a private artifact in your own claude.ai account and gives you its link.
3. **Install the app:** open that link in the Claude desktop app, click **Install as app**, open **Session Inbox** from `~/Applications/Claude Apps/` and click **Allow access**. It asks for full access (to read `~/.claude/attention` and run `/usr/bin/open`), the menu bar item, notifications and shortcuts.
4. **Optional:** ask `/session-inbox` to start Claude and the app at login, or to set up SwiftBar instead of the app.

**To update the app** after a plugin update, ask `/session-inbox` to update the app. It republishes your copy, and the app shows "This app has a new version". Click **Reload**.

**If the app says full access is unavailable:** your claude.ai organization has "Allow artifact apps full access to the computer" turned off. Ask an org admin to turn it on, or use the SwiftBar fallback (ask `/session-inbox`).

## Using it

- **Menu bar:** the number of sessions waiting for you. The icon turns red when one needs approval. Click it for the list; pick a row to open that session.
- **Window** (⌥⌘J): rows sorted by needs approval, then error, then waiting, oldest first. Each row shows the title, project · branch, how long it has waited, and the last message. Each row has **Later** (move it to the **Later** list below Working: still to come back to, but out of the quick unblocking flow, with no count, no notifications and no 12 h expiry) and **Done** (remove it from every list). Both hold until the session does something new, such as your next prompt; then it rejoins the normal flow. Later rows have **Back** and **Done**. Working sessions sit in a collapsed **Working (n)** section. So do sessions that finished their turn while a background job they started (a shell command, an agent) is still running: Claude Code wakes them when it finishes, so they aren't waiting for you yet. They show the job's description and move to the inbox when Claude comes back.
- **⌥⌘K**, from any app, opens the next session in "Waiting for you". Press it again to step down the list; it wraps to the top.
- The session open in Claude right now is highlighted with a **Viewing** tag.
- **Notifications** fire when a session has been waiting for 20 s (change this in Settings), so you aren't pinged while you're already in it. Several at once become one notification.
- **To do:** things you must act on, below the waiting sessions. Three types: **Decide** (Claude waits for your answer), **Do** (only you can do it) and **Hand off** (Claude can do it once you start it). Click an item to open the session it came from, or its link. **Done** has an Undo; **Later** moves it to the Later list. To-do items never expire, send no notifications and don't change the menu bar count.
- **`/todo`** in any session shows the list; `/todo add …` adds to it. A scheduled job can fill it with `bin/todo apply` (see `skills/todo/SKILL.md`), for example a daily review of your sessions.
- **Settings and diagnostics:** notification delay, hide-after hours (12 h by default), link format, Claude app version, hook installed, watcher status, permissions.
- **Terminal CLI sessions** show too, marked `(terminal)`. Clicking one copies a `claude --resume` command.

## Demo mode

To show the app without your real sessions (for screenshots or a talk), write made-up sessions to `~/.claude/attention/demo.json`, in the same shape the app's watcher prints: `{"sessions": [...], "desktop": {...}, "alive": [...], "marks": {"<session_id>": "later" | "done"}, "todos": [...]}`. While the file exists, the app shows only its contents and sends no notifications. Delete the file to go back to your real sessions.

## Verify it works

```bash
ls ~/.claude/attention/sessions/
```
```bash
jq '{status, title, desktop_id, since}' ~/.claude/attention/sessions/*.json
```

1. Send a prompt in any desktop session. Its file shows `"status": "working"`.
2. Let it finish. Within about 2 s it shows `"waiting"`, the menu-bar count goes up, and the row appears.
3. Click the row. The desktop app comes forward on that session.
4. Reply. The row leaves the inbox.

To record raw hook payloads, for example to confirm permission-prompt events:
```bash
touch ~/.claude/attention/debug
```
Then read `~/.claude/attention/debug.log`. It contains your prompts, so turn it off afterwards:
```bash
rm ~/.claude/attention/debug ~/.claude/attention/debug.log
```

## Tests

```bash
python3 -m unittest discover tests
```

## Uninstall

1. `/plugin uninstall session-inbox`
2. Delete `~/Applications/Claude Apps/Session Inbox.app` and its Login Item, if you added one.
3. Optionally `rm -rf ~/.claude/attention`. This also deletes your to-do list.

If you set this up before the plugin existed (with `install.sh`), run `./uninstall.sh` once: it removes only those old hook entries from `settings.json` (backup first), so events don't run twice.

## Limits

- `claude://` routes and the desktop's session records are undocumented and may change with any app update. See `FINDINGS.md`.
- Clicking a macOS notification can't open a specific session, because the artifact API has no notification click handler. Use ⌥⌘K or the menu.
- The installed app needs you online and signed in to Claude. The hook keeps recording offline.
