# Step 0 findings

Tested 2026-12-06 on **Claude desktop 6.28899.6**, bundled Claude Code CLI **2.1.330**, macOS (Darwin 25.6).

## 1. Hooks fire in desktop-app Code sessions: yes

- The desktop app runs each Code session as the bundled CLI (`…/Claude/claude-code/<ver>/…/claude --output-format stream-json … --setting-sources=user,project,local --settings <app's own>`). `user` is among the setting sources, so `~/.claude/settings.json` hooks load.
- A debug hook on every event logged events from this desktop session and from other desktop sessions that were already running.
- **Hooks hot-reload.** Sessions that were already open started firing the new hooks within a second of `settings.json` changing, with no restart. The spec's "new sessions only" is too cautious for this version.
- No transcript-watching fallback is needed.

### Events observed (real payloads)

| Event | Seen | Useful fields beyond `session_id`, `cwd`, `transcript_path`, `hook_event_name` |
|---|---|---|
| `UserPromptSubmit` | yes | `prompt`, **`session_title`** (the desktop sidebar title), `prompt_id`, `permission_mode` |
| `PreToolUse` / `PostToolUse` | yes | `tool_name`, `tool_input`, `tool_use_id`, `duration_ms` (Post) |
| `Stop` | yes | **`last_assistant_message`**, `stop_hook_active`, `background_tasks`, `session_crons` |
| `SubagentStop` | yes | `agent_id`, `agent_transcript_path` (ignored, per spec) |
| `SessionEnd` | yes | `reason`: `"other"` when the **desktop app ends an idle session's CLI process** |
| `PermissionRequest`, `Notification` (`permission_prompt`, `idle_prompt`), `StopFailure` | **not observed** | Sessions run in auto permission mode, so no prompt came up during the test. The desktop uses `--permission-prompt-tool=stdio`. The hook handles the documented payloads (`tool_name`/`tool_input`, `notification_type`/`message`, `error`). Turn on debug logging (README) to confirm them on your machine. |

Order for a normal turn: `UserPromptSubmit` → (`PreToolUse` → `PostToolUse`)* → `SubagentStop`* → `Stop`.

**Design consequence:** the desktop app ends idle CLI processes (`SessionEnd`, reason `other`) while the session is still in the sidebar, often still waiting for a reply. So:
- On `SessionEnd`, the hook **keeps** an entry that is `waiting`/`needs_approval`/`error` (marked `ended: true`). It deletes the entry only for `working` sessions, or for reasons `clear`, `logout` and `prompt_input_exit`.
- The UI does **not** treat a dead `pid` as "gone" for waiting sessions. It uses the dead `pid` only to drop stale `working` entries. Sessions you archive in the app are hidden using the desktop record's `isArchived`.

## 2. Mapping hook `session_id` to the desktop `local_<id>`: solved

`~/Library/Application Support/Claude/claude-code-sessions/<account>/<org>/local_<id>.json`, one file per desktop session (read only):

```
sessionId               "local_c052dc99-…"          ← desktop id
cliSessionId            "67b23a92-…"                ← equals hook session_id
lastAssistantCliSessionId
title, titleSource      sidebar title (auto or user-renamed)
isArchived, cwd, createdAt, lastActivityAt, lastFocusedAt (written lazily)
```

- The hook scans these once per session (byte search for `"cliSessionId":"<id>"`, about 20 ms for 36 files) and caches `desktop_id` in the state file.
- The UI re-reads the records every 5 s for live titles (renames) and archived state.
- This is internal storage: expect it to change with app updates. If the mapping breaks, rows still show but open the generic `needs-input` route instead of the exact session.

## 3. Deep links: per-session links work

Tested by opening the link, then reading the app's window layout to see which session was in the main pane.

| URL | Result on 6.28899.6 |
|---|---|
| `claude://claude.ai/epitaxy/local_<id>` | ✅ opens that session. This is the format the app itself hands out as a session's "link" (`get_session` → `link`). **Used as the primary link.** |
| `claude://code/continue?session=local_<id>` | ✅ opens that session. The app uses it for Spotlight and "Continue last". Offered as an alternative in the app's settings. |
| `claude://code/needs-input?session=local_<id>` | ⚠️ jumps only if that session is currently flagged as waiting in the app. Otherwise it shows the sessions page. The Dock menu uses it for waiting sessions. Not used for rows. |
| `claude://code/needs-input` | Generic fallback: next waiting session, or the sessions list. Used for "Open next" when the inbox is empty. |

- `open` exits 0 whether or not the app handled the route, so failures are silent. The Inbox shows the app version in Settings and diagnostics, and warns when it differs from 6.28899.6.
- The app bundle contains a `disableDeepLinks` policy check. If your org sets it, no link works.

## 4. Artifact desktop API (contract 0.2.103): what changed from the spec

- **Notifications are text-only** (`notification.show({body})`), with no click handler. "Click a notification to open that session" isn't possible. The notification names the session(s) and says ⌥⌘K opens the oldest.
- **Menu-bar items can't use `claude://` hrefs** (http/https only). Rows run `/usr/bin/open <url>` through `childProcess.spawn` with an args array. URLs are built only from ids matching `^local_[A-Za-z0-9-]{8,80}$`.
- **There is no file-watch API**, and timers in a hidden window can be throttled. The app runs a small Python watcher as a child process. It prints a JSON snapshot when the folder changes and a heartbeat every 5 s. That output is event-driven, so updates keep arriving with the window closed.
- The menu-bar icon is a template inbox glyph with the count as its title. It switches to a red alert icon when any session needs approval.

## 5. Hook overhead

`attn-hook` under Homebrew Python 3.15 (`-I -S`): about **40 ms** per event end to end, including process start and the first-time desktop scan. Repeated `PreToolUse`/`PostToolUse` events while already `working` skip the write (it refreshes at most every 30 s). The git branch is read from `.git/HEAD` directly, with no subprocess. macOS's `/usr/bin/python3` (3.9) starts about 50 ms slower. `install.sh` picks the fastest Python 3.9+ it finds.

## 6. Installed app blocked by org policy; SwiftBar used instead

- The installed Session Inbox showed `full-access: unavailable`. The Claude app gates artifact apps with three policy keys: `isArtifactAppsEnabled`, `isArtifactAppPermissionsEnabled` and `isArtifactAppFullAccessEnabled` ("Allow artifact apps full access to the computer", fails closed). No MDM profile or local config sets them, so the last one comes from the claude.ai organization and is off. Without full access the app has no `fs` or `childProcess`, so it can't read `~/.claude/attention` or run `open`.
- Fallback: SwiftBar 2.1.1 (Homebrew cask) with `swiftbar/attn.2s.py` symlinked into `~/Library/Application Support/SwiftBar/Plugins`. SwiftBar runs it with a minimal `PATH`, so it uses `/usr/bin/python3` 3.9: about 70 ms per run, every 2 s. Confirmed SwiftBar runs it on schedule and the output is correct. Row clicks use the same verified `claude://claude.ai/epitaxy/local_<id>` links.

## 7. Full access enabled (2026-12-10): the installed app works

- After the org turned on "Allow artifact apps full access to the computer", the app's gate changed from `unavailable` to `prompt`. One **Allow access** click granted it. The watcher child process started and the window listed every waiting session from `~/.claude/attention`.
- **Bug found and fixed:** quitting the Claude app ends every session's CLI process (`SessionEnd`, reason `other`). The hook stamped a fresh `updated` on each kept entry, which reset the 12 h hide-after clock and brought back 2-day-old rows (15 shown instead of 3). The hook now leaves `updated` alone on `SessionEnd`. The page and the SwiftBar plugin age waiting rows from `since`, so entries the old hook already stamped are also handled.
- A published update shows "This app has a new version" in the installed app. It loads only after you click **Reload**.

## 8. Packaged as a plugin (2026-12-10)

- The hook now ships in the `session-inbox` plugin (`hooks/hooks.json` runs `python3 -I -S ${CLAUDE_PLUGIN_ROOT}/bin/attn-hook`, with no shell). `claude plugin validate` passes. Installed from this folder as a directory marketplace.
- **Plugin hooks load when a session's process starts, not on hot reload.** Removing the old `settings.json` hook took effect in running sessions at once, but the plugin's hooks did not appear there. A fresh process ran them: `UserPromptSubmit`, `StopFailure` (that headless CLI's sign-in had expired, the first real `StopFailure` payload) and `SessionEnd`. Desktop sessions restart their process after the app ends an idle one, so they pick the plugin up on their next message.
- **Verified in desktop sessions:** after their processes restarted, desktop sessions ran the plugin's hooks (`UserPromptSubmit`, `PreToolUse`/`PostToolUse`, and the first real `PermissionRequest` and `Notification` payloads).
- **Headless runs are skipped.** Tools that probe Claude with `claude -p` (seen: prompt `x`, plan mode, a Python temp folder, every few minutes) created "error · authentication_failed" rows nobody could act on. Hooks get `CLAUDE_CODE_SESSION_ATTENDED=0` in headless runs and `1` in desktop sessions (with `CLAUDE_CODE_ENTRYPOINT=claude-desktop`). The hook now ignores unattended sessions and deletes any file they left. Debug lines also record these two variables.

## 9. Background jobs: `background` status (2026-12-10)

- A session that ends its turn with a background job running ("1 background command running") was shown as waiting, though Claude will resume by itself when the job ends.
- Measured `Stop` payload: `background_tasks` is a list of `{id, type, status, description, command?}`. Types seen: `shell` (a `run_in_background` command) and `monitor` (for example the artifact-comment watch auto-armed on publish). When a job finishes, Claude Code starts a new turn: `UserPromptSubmit` with a `<task-notification>` prompt.
- The hook now sets status `background` on `Stop` when any task is running and isn't a `monitor` (monitors are long-lived watchers, not pending results). It keeps up to 3 descriptions in `background` plus `background_count`. An `idle_prompt` notification doesn't override it. On `SessionEnd` it becomes `waiting`, since the job died with the process.
- The app shows `background` rows under Working with "Running: <job>", with no count and no notification. If the process is gone without a `SessionEnd`, the row moves to the inbox as waiting. The SwiftBar plugin doesn't list them.
- No LLM classification was needed. That stays a possible later step for sessions whose last message says "I'll report back" with no job running.
