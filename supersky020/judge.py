import json, os, sys
out, expect, rid = sys.argv[1:4]
try:
    vals = json.load(open(os.path.join(out, "judge.json")))
except Exception:
    vals = []
norm = lambda s: s.replace("\u200e", "").replace("\u200f", "").replace(",", "").strip()
if vals and isinstance(vals[0], str):  # static 模式：只有 AXStaticText；最后一个是结果显示区，前一个是算式
    texts = vals
    display = norm(texts[-1]) if texts else None
    expr = norm(texts[-2]) if len(texts) > 1 else None
    ok = display == expect
else:
    texts = [x.get("v", "") for x in vals]
    display, expr = None, None
    ok = any(expect in v for v in texts)
end, srcs, steps = {}, set(), []
p = os.path.join(out, "run.jsonl")
if os.path.exists(p):
    for l in open(p):
        try:
            j = json.loads(l)
        except Exception:
            continue
        if j.get("type") == "run-end":
            end = j
        if j.get("type") == "step":
            srcs.add(j.get("source"))
            steps.append({k: j.get(k) for k in ("step", "source", "tool", "batchSize", "axReadMs", "llmMs", "execMs", "verifyMs", "ms", "verdict")})
wall = None
try:
    wall = int(open(os.path.join(out, "wall_ms")).read().strip())
except Exception:
    pass
pre = None
try:
    pre = json.load(open(os.path.join(out, "pre-trial.jsonl")))
except Exception:
    pass
r = {"id": rid, "judge_ok": ok, "display": display, "expression": expr, "pre_trial": pre, "status": end.get("status"), "totalMs": end.get("totalMs"), "wall_ms_process": wall,
     "llmCalls": end.get("llmCalls"), "llmMsSum": end.get("llmMsSum"), "axReadMsSum": end.get("axReadMsSum"), "execMsSum": end.get("execMsSum"), "verifyMsSum": end.get("verifyMsSum"),
     "instant": end.get("instant"), "steps": end.get("steps"), "tokens": end.get("tokens"), "sources": sorted(s for s in srcs if s), "stepDetail": steps}
json.dump(r, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False)
short = {k: v for k, v in r.items() if k != "stepDetail"}
print(json.dumps(short, ensure_ascii=False))
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write("`" + json.dumps(short, ensure_ascii=False) + "`\n\n")
