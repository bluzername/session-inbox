#!/bin/sh
# Remove only the hook entries install.sh added (commands pointing at
# ~/.claude/attention/attn-hook). Everything else in settings.json is kept.
# Pass --purge to also delete ~/.claude/attention.
set -eu

SETTINGS="$HOME/.claude/settings.json"
DEST="$HOME/.claude/attention"

if [ -f "$SETTINGS" ]; then
  cp "$SETTINGS" "$SETTINGS.bak-$(date +%Y%m%d-%H%M%S)"
  python3 -I -S - "$SETTINGS" <<'EOF'
import json, sys, os
path = sys.argv[1]
MARK = "/.claude/attention/attn-hook"
with open(path) as f:
    s = json.load(f)
hooks = s.get("hooks")
removed_any = False
if isinstance(hooks, dict):
    for ev in list(hooks):
        groups = hooks[ev]
        if not isinstance(groups, list):
            continue
        out, changed = [], False
        for g in groups:
            hs = g.get("hooks", [])
            kept = [h for h in hs if MARK not in (h.get("command") or "")]
            if len(kept) == len(hs):
                out.append(g)              # untouched group
                continue
            changed = True
            if kept:
                g = dict(g); g["hooks"] = kept; out.append(g)
            # else: group held only our entry -> drop it
        if not changed:
            continue
        if out:
            hooks[ev] = out
        else:
            del hooks[ev]                  # event list only held our entries
            removed_any = True
    if not hooks and removed_any:
        del s["hooks"]
tmp = path + ".tmp"
with open(tmp, "w") as f:
    json.dump(s, f, indent=2, ensure_ascii=False)
    f.write("\n")
os.replace(tmp, path)
EOF
  echo "Removed attn-hook entries from $SETTINGS"
fi

if [ "${1:-}" = "--purge" ]; then
  rm -rf "$DEST"
  echo "Deleted $DEST"
else
  echo "Left $DEST in place (run with --purge to delete it)"
fi
