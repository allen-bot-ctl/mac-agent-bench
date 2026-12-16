#!/usr/bin/env python3
"""把「最前应用切换」放到时间线上，判断是谁造成的。用法：focus_timeline.py OUT_DIR
读 focus.jsonl（采样，t=相对采样开始的毫秒）、events.json（工作流各时刻的 epoch 毫秒）、run.jsonl（run-start 的 ISO 时间 + 每步 atMs/ms）。
对每次切换给出：绝对时刻、距各事件的毫秒数、落在 SuperSky 的哪一步（工具、是否前台兜底、该步各次驱动调用）。
归因：切换发生在采样开始之前/打开 deck 与预启动阶段 → workflow；落在 SuperSky 某一步的执行区间 → supersky（并给出那一步）；其余 → unknown。"""
import json, os, sys, datetime
out = sys.argv[1]
def load(n, d=None):
    try: return json.load(open(os.path.join(out, n)))
    except Exception: return d
ev = load("events.json", {})
rows = []
for l in open(os.path.join(out, "focus.jsonl")):
    try: rows.append(json.loads(l))
    except Exception: pass
steps, run0 = [], None
p = os.path.join(out, "run.jsonl")
if os.path.exists(p):
    for l in open(p):
        try: j = json.loads(l)
        except Exception: continue
        if j.get("type") == "run-start":
            run0 = int(datetime.datetime.fromisoformat(j["time"].replace("Z", "+00:00")).timestamp() * 1000)
        if j.get("type") == "step" and run0 is not None:
            s0 = run0 + (j.get("atMs") or 0)
            steps.append({"step": j.get("step"), "tool": j.get("tool"), "foreground": bool(j.get("foreground")), "start": s0, "end": s0 + (j.get("ms") or 0),
                          "attempts": [{"kind": a.get("kind"), "delivery": a.get("delivery"), "ok": a.get("ok"), "code": a.get("code")} for a in (j.get("attempts") or [])]})
s_ms = ev.get("sampler_start_ms")
res = {"events": ev, "run_start_ms": run0, "changes": []}
prev = rows[0]["front"] if rows else None
for r in rows[1:]:
    if r["front"] != prev:
        ab = (s_ms + r["t"]) if s_ms else None
        c = {"t_sampler_ms": r["t"], "abs_ms": ab, "from": prev, "to": r["front"]}
        if ab:
            c["vs_events_ms"] = {k: ab - v for k, v in ev.items() if isinstance(v, (int, float))}
            if run0: c["vs_run_start_ms"] = ab - run0
            hit = [s for s in steps if s["start"] - 300 <= ab <= s["end"] + 300]
            if hit: c["supersky_step"] = hit[0]; c["cause"] = "supersky（第 %s 步 %s%s）" % (hit[0]["step"], hit[0]["tool"], "，前台兜底" if hit[0]["foreground"] else "")
            elif run0 and ab < run0: c["cause"] = "workflow（任务开始之前：采样开始后、SuperSky 启动前）"
            else: c["cause"] = "unknown（不在任何一步的执行区间内）"
        res["changes"].append(c)
        prev = r["front"]
json.dump(res, open(os.path.join(out, "focus.timeline.json"), "w"), ensure_ascii=False)
print(json.dumps([{"t": c["t_sampler_ms"], "to": c["to"], "cause": c.get("cause"), "vs_run_start_ms": c.get("vs_run_start_ms")} for c in res["changes"]], ensure_ascii=False))
