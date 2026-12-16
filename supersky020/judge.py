import json, os, sys
out, expect, rid = sys.argv[1:4]
try:
    vals = [x.get("v", "") for x in json.load(open(os.path.join(out, "judge.json")))]
except Exception:
    vals = []
norm = lambda s: s.replace("\u200e", "").replace("\u200f", "").replace(",", "").strip()
ok = any(norm(v) == expect for v in vals) if expect.isdigit() else any(expect in v for v in vals)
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
            steps.append({k: j.get(k) for k in ("step", "source", "tool", "batchSize", "axReadMs", "llmMs", "execMs", "verifyMs", "verdict")})
r = {"id": rid, "judge_ok": ok, "display": [v for v in vals if norm(v).replace(".", "").isdigit()][:4], "status": end.get("status"), "totalMs": end.get("totalMs"),
     "llmCalls": end.get("llmCalls"), "llmMsSum": end.get("llmMsSum"), "axReadMsSum": end.get("axReadMsSum"), "execMsSum": end.get("execMsSum"), "verifyMsSum": end.get("verifyMsSum"),
     "instant": end.get("instant"), "steps": end.get("steps"), "tokens": end.get("tokens"), "sources": sorted(s for s in srcs if s), "under20s": (end.get("totalMs") or 1e9) < 20000, "stepDetail": steps}
json.dump(r, open(os.path.join(out, "result.json"), "w"), ensure_ascii=False)
print(json.dumps({k: v for k, v in r.items() if k != "stepDetail"}, ensure_ascii=False))
with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write("`" + json.dumps({k: v for k, v in r.items() if k != "stepDetail"}, ensure_ascii=False) + "`\n\n")
