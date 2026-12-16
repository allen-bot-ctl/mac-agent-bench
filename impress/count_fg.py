#!/usr/bin/env python3
"""数一次试验里前台兜底的步数（step 的 foreground=true）。用法：count_fg.py run.jsonl"""
import json, sys
n = 0
try:
    for l in open(sys.argv[1]):
        try: j = json.loads(l)
        except Exception: continue
        if j.get("type") == "step" and j.get("foreground"): n += 1
except Exception: pass
print(n)
