import json, sys
a = json.load(open(sys.argv[1])); res = a.get("result") or {}
end = {"type": "run-end", "status": res.get("status"), "totalMs": res.get("ms"), "llmCalls": a.get("llmCalls"), "steps": res.get("steps"), "tokens": res.get("tokens"), "instant": None, "agent_wall_ms": a.get("wall_ms")}
open(sys.argv[2], "w").write(json.dumps(end, ensure_ascii=False) + "\n")
