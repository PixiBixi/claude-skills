#!/usr/bin/env python3
"""Where the time goes, per day, from the transcripts: trivial Bash commands (permission check
and hook overhead), every Bash command, and model replies. Prints a table, no command text."""
import glob, json, os, re, sys, time
from collections import defaultdict
from datetime import datetime

DAYS = int(os.environ.get("AUDIT_DAYS", "10"))
SINCE = time.time() - DAYS * 86400
# One short read-only command, nothing chained: its own runtime is near zero.
TRIVIAL = re.compile(r"\s*(git (status|log|diff|branch|show)|ls|rg|command rg|sed -n|head|wc|jq|cat)( [^;&\n]*)?")

def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

def pct(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, int(len(v) * p))]

bash, replies = defaultdict(list), {}
seen = set()  # a forked or resumed session copies earlier records
for f in glob.glob(os.path.expanduser("~/.claude/projects/**/*.jsonl"), recursive=True):
    if os.path.getmtime(f) < SINCE: continue
    pending, last_user = {}, None
    for line in open(f, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        if not isinstance(d, dict): continue
        m, stamp = d.get("message"), d.get("timestamp")
        if not stamp or not isinstance(m, dict): continue
        t = ts(stamp)
        blocks = [b for b in m["content"] if isinstance(b, dict)] if isinstance(m.get("content"), list) else []
        if d.get("type") == "assistant":
            for b in blocks:
                if b.get("type") == "tool_use" and b.get("name") == "Bash":
                    pending[b["id"]] = (t, str((b.get("input") or {}).get("command", "")), d.get("version", "?"))
            if last_user and t >= SINCE and m.get("model") != "<synthetic>":
                day = datetime.fromtimestamp(t).strftime("%m-%d")
                out = (m.get("usage") or {}).get("output_tokens", 0)
                # One record per content block: the last one closes the reply.
                key, old = m.get("id"), replies.get(m.get("id"))
                if old is None or old[0] == f:
                    replies[key] = (f, day, m.get("model", "?"), t - last_user, max(out, old[4] if old else 0))
        elif d.get("type") == "user":
            last_user = t
            for b in blocks:
                call = pending.pop(b.get("tool_use_id"), None)
                if not call or call[0] < SINCE or b["tool_use_id"] in seen: continue
                seen.add(b["tool_use_id"])
                start, cmd, version = call
                day = datetime.fromtimestamp(start).strftime("%m-%d")
                bash[(day, "all", "-")].append(t - start)
                if TRIVIAL.fullmatch(cmd): bash[(day, "trivial", version)].append(t - start)

if not bash and not replies:
    sys.exit(f"no transcript in the last {DAYS} days")

print(f"{'day':6}{'bash':9}{'version':10}{'n':>6}{'p50 s':>8}{'p90 s':>8}")
for (day, kind, version), v in sorted(bash.items()):
    print(f"{day:6}{kind:9}{version:10}{len(v):6}{pct(v, .5):8.2f}{pct(v, .9):8.2f}")

models = defaultdict(list)
for _, day, model, wait, out in replies.values():
    models[(day, model)].append((wait, out))
print(f"\n{'day':6}{'model':28}{'n':>6}{'p50 s':>8}{'p90 s':>8}{'out p50':>9}")
for (day, model), v in sorted(models.items()):
    waits, outs = zip(*v)
    print(f"{day:6}{model:28}{len(v):6}{pct(waits, .5):8.1f}{pct(waits, .9):8.1f}{pct(outs, .5):9}")
