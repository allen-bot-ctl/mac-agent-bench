import json, glob, os, sys, statistics
rows = []
for f in glob.glob("/workspace/projects/mac-agent-bench/agg/*/*/result.json"):
    r = json.load(open(f)); r["run_id"] = f.split("/")[-3]; rows.append(r)
json.dump(rows, open("/workspace/projects/mac-agent-bench/agg/all.json", "w"), ensure_ascii=False, indent=1)
for r in sorted(rows, key=lambda r: (r["task"], r["contestant"], r["rep"])):
    print(r["task"], r["contestant"], r["rep"], "OK" if r["success"] else "--", r["wall_s"], "calls", r.get("model_calls"), "tok", r.get("prompt_tokens"), r.get("completion_tokens"), "steps", r.get("steps"), r.get("agent_status") or "", (r.get("agent_reason") or "")[:80], (r.get("agent_tail") or "")[-160:].replace("\n"," | ") if not r["success"] else "", "base", r.get("base"))
