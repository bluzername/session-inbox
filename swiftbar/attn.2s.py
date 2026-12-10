#!/usr/bin/env python3
# <xbar.title>Claude Session Inbox</xbar.title>
# <xbar.desc>Claude Code sessions waiting for you (reads ~/.claude/attention).</xbar.desc>
# <swiftbar.hideRunInTerminal>true</swiftbar.hideRunInTerminal>
# <swiftbar.hideLastUpdated>true</swiftbar.hideLastUpdated>
# <swiftbar.hideDisablePlugin>true</swiftbar.hideDisablePlugin>
# <swiftbar.hideSwiftBar>true</swiftbar.hideSwiftBar>
"""SwiftBar fallback for the Session Inbox: count in the menu bar, rows below.
Copy (or symlink) into your SwiftBar plugin folder. Refreshes every 2 s."""
import glob, json, os, re, time

H = os.path.expanduser("~")
STATE = os.path.join(H, ".claude", "attention", "sessions")
DESK = os.path.join(H, "Library", "Application Support", "Claude", "claude-code-sessions")
STALE_H = 12
PRIO = {"needs_approval": 0, "error": 1, "waiting": 2}
MARK = {"needs_approval": "●", "error": "▲", "waiting": "○"}
ID_RE = re.compile(r"^local_[A-Za-z0-9-]{8,80}$")


def clean(s, n=70):
    s = " ".join(str(s or "").split()).replace("|", "¦")
    return s if len(s) <= n else s[: n - 1] + "…"


def ts(s):
    try:
        return time.mktime(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
    except Exception:
        return 0


def age(sec):
    m = int(sec // 60)
    return "now" if m < 1 else f"{m}m" if m < 60 else f"{m // 60}h {m % 60:02d}m"


desk = {}
for f in glob.glob(os.path.join(DESK, "*", "*", "local_*.json")):
    try:
        r = json.load(open(f))
        desk[r.get("sessionId")] = r
    except Exception:
        pass

now = time.time()
rows = []
for f in glob.glob(os.path.join(STATE, "*.json")):
    try:
        s = json.load(open(f))
    except Exception:
        continue
    d = desk.get(s.get("desktop_id"))
    if s.get("status") not in PRIO or (d and d.get("isArchived")):
        continue
    if now - ts(s.get("since") or s.get("updated", "")) > STALE_H * 3600:
        continue
    s["title"] = (d or {}).get("title") or s.get("title") or s.get("project") or "Untitled"
    rows.append(s)
rows.sort(key=lambda s: (PRIO[s["status"]], ts(s.get("since", ""))))

n = len(rows)
approval = any(s["status"] == "needs_approval" for s in rows)
if n:
    print(f"● {n} | color={'#e5402a' if approval else '#2f6fde'} sfimage=tray.full")
else:
    print("| sfimage=tray")
print("---")
if not rows:
    print("Nothing is waiting for you | color=gray")
for s in rows:
    did = s.get("desktop_id") or ""
    meta = " · ".join(x for x in (s.get("project"), s.get("git_branch"), age(now - ts(s.get("since", "")))) if x)
    line = f"{MARK[s['status']]} {clean(s['title'])}  —  {clean(meta, 50)}"
    if ID_RE.match(did):
        print(f"{line} | href=claude://claude.ai/epitaxy/{did}")
    else:
        print(f"{line} (terminal) | color=gray")
    if s.get("message"):
        print(f"--{clean(s['message'], 110)} | size=11 color=gray")
print("---")
print("Open next waiting session | href=claude://code/needs-input")
