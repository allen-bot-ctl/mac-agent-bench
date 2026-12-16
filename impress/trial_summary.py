#!/usr/bin/env python3
"""把一次试验的 run.jsonl（run-end 与各 step）+ judge.json + focus.result.json 合成 result.json。用法：trial_summary.py OUT_DIR ID"""
import json, os, sys
out, rid = sys.argv[1:3]
def load(n, d=None):
    try: return json.load(open(os.path.join(out, n)))
    except Exception: return d
end, steps, attempts, fg, llm_ms = {}, 0, 0, 0, []
p = os.path.join(out, "run.jsonl")
if os.path.exists(p):
    for l in open(p):
        try: j = json.loads(l)
        except Exception: continue
        if j.get("type") == "run-end": end = j
        if j.get("type") == "step":
            steps += 1; attempts += len(j.get("attempts") or [])
            if j.get("foreground"): fg += 1
        if j.get("type") in ("step", "finish", "text-only") and j.get("llmMs") is not None: llm_ms.append(j["llmMs"])
wall = None
try: wall = int(open(os.path.join(out, "wall_ms")).read().strip())
except Exception: pass
judge, focus = load("judge.json", {}), load("focus.result.json", {})
r = {"id": rid, "success": bool(judge.get("success")), "completeness": judge.get("completeness"), "status": end.get("status"), "reason": end.get("reason"), "reasonCode": end.get("reasonCode"),
     "thinking": None, "totalMs": end.get("totalMs"), "wall_ms_process": wall, "llmCalls": end.get("llmCalls"), "llmMsSum": end.get("llmMsSum"), "llmMsMax": max(llm_ms) if llm_ms else None,
     "tokens": end.get("tokens"), "steps": steps, "driverCalls": steps + attempts, "foregroundSteps": fg, "judge": judge,
     "focus_zero_change": focus.get("zero_change"), "focus_causes": focus.get("causes"), "focus_front_changes": focus.get("front_changes"), "focus_mouse_changes": focus.get("mouse_changes")}
for l in open(p) if os.path.exists(p) else []:
    try: j = json.loads(l)
    except Exception: continue
    if j.get("type") == "run-start": r["thinking"] = j.get("thinking"); break
json.dump(r, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False)
print(json.dumps({k: v for k, v in r.items() if k not in ("judge", "focus_front_changes", "focus_mouse_changes")}, ensure_ascii=False))
