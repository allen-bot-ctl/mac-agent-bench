#!/bin/bash
# 跑一次：任务 选手 轮次；判官独立判分
set -u
T="$1"; C="$2"; N="$3"
OUT="$PWD/out"; mkdir -p "$OUT"
MODEL=deepseek-flash; TMO=180
case "$T" in
  calc) TASK="打开计算器，算 587+129";;
  textedit) TASK="打开文本编辑，新建一个文档，输入 Hello Bench 2026";;
  finder) TASK="在访达里，在桌面上新建一个名为 bench-folder 的文件夹";;
  electron) TASK="$ELECTRON_TASK";;
esac
killall Calculator TextEdit 2>/dev/null; rm -rf "$HOME/Desktop/bench-folder"; sleep 1
python3 bench/proxy.py 8899 "$OUT/llm.jsonl" & PXY=$!; sleep 1
T0=$(python3 -c 'import time;print(time.time())')
if [ "$C" = supersky ]; then
  RES="$HOME/bench/SuperSky.app/Contents/Resources"
  ELECTRON_RUN_AS_NODE=1 SKY_RES="$RES" SKY_BASE=http://127.0.0.1:8899 SKY_OUT="$OUT/agent.json" MODEL=$MODEL TASK="$TASK" TMO=$((TMO-5)) \
    perl -e 'alarm shift; exec @ARGV' $TMO "$HOME/bench/SuperSky.app/Contents/MacOS/SuperSky" bench/sky-run.cjs > "$OUT/agent.log" 2>&1
  RC=$?
else
  FREEFALL_DEEPSEEK_BASE_URL=http://127.0.0.1:8899 perl -e 'alarm shift; exec @ARGV' $TMO \
    freefall run --live --yes-live --text "$TASK" --provider deepseek:$MODEL --decider local --max-turns 15 --runs-dir "$OUT/ffruns" > "$OUT/agent.log" 2>&1
  RC=$?
fi
T1=$(python3 -c 'import time;print(time.time())')
sleep 1
case "$T" in
  calc) "$HOME/bench/axread" com.apple.calculator > "$OUT/judge.json" 2>&1;;
  textedit) "$HOME/bench/axread" com.apple.TextEdit > "$OUT/judge.json" 2>&1;;
  finder) ls -la "$HOME/Desktop" > "$OUT/judge.txt" 2>&1;;
  electron) bash -c "$ELECTRON_JUDGE" > "$OUT/judge.txt" 2>&1;;
esac
screencapture -x "$OUT/end.png"
kill $PXY 2>/dev/null
python3 - "$T" "$C" "$N" "$RC" "$T0" "$T1" "$OUT" <<'PY'
import sys, json, os, re, glob, collections
T, C, N, RC, T0, T1, OUT = sys.argv[1:]
r = dict(task=T, contestant=C, rep=int(N), rc=int(RC), wall_s=round(float(T1) - float(T0), 1))
ok = False
if T in ("calc", "textedit"):
    try: vals = json.load(open(f"{OUT}/judge.json"))
    except Exception: vals = []
    texts = [v["v"] for v in vals]
    if T == "calc":
        nums = [re.sub(r"[^0-9.\-]", "", s) for s in texts]
        ok = "716" in nums
        r["judge_seen"] = [s for s in texts if re.search(r"\d", s)][:8]
    else:
        ok = any("Hello Bench 2026" in s for s in texts)
        r["judge_seen"] = [s[:80] for s in texts if v_ok(s)] if False else [s[:80] for s in texts if "Hello" in s or "Bench" in s][:5]
elif T == "finder":
    ok = os.path.isdir(os.path.expanduser("~/Desktop/bench-folder"))
else:
    ok = "BENCH_OK" in open(f"{OUT}/judge.txt").read()
r["success"] = ok
calls = []
if os.path.exists(f"{OUT}/llm.jsonl"):
    calls = [json.loads(l) for l in open(f"{OUT}/llm.jsonl") if l.strip()]
chat = [c for c in calls if "chat/completions" in (c.get("path") or "")]
r["model_calls"] = len(chat)
r["http_errors"] = [c["status"] for c in chat if c["status"] != 200]
r["prompt_tokens"] = sum((c.get("usage") or {}).get("prompt_tokens", 0) or 0 for c in chat)
r["completion_tokens"] = sum((c.get("usage") or {}).get("completion_tokens", 0) or 0 for c in chat)
r["cache_hit_tokens"] = sum((c.get("usage") or {}).get("prompt_cache_hit_tokens", 0) or 0 for c in chat)
r["images_sent"] = sum(c.get("images", 0) for c in chat)
r["models"] = sorted({str(c.get("model")) for c in chat})
if C == "supersky":
    try:
        a = json.load(open(f"{OUT}/agent.json")); res = a.get("result") or {}
        r.update(agent_status=res.get("status"), agent_reason=str(res.get("reason") or res.get("summary") or "")[:300],
                 steps=res.get("steps"), agent_ms=res.get("ms"), agent_internal_calls=a.get("llmCalls"))
    except Exception as e:
        r["agent_status"] = "no-output"; r["agent_reason"] = open(f"{OUT}/agent.log").read()[-600:]
else:
    ev = collections.Counter()
    for f in glob.glob(f"{OUT}/ffruns/**/*.jsonl", recursive=True):
        for l in open(f):
            try: ev[json.loads(l).get("type") or json.loads(l).get("event") or "?"] += 1
            except Exception: pass
    r["ff_events"] = dict(ev)
    log = open(f"{OUT}/agent.log", errors="replace").read()
    r["agent_tail"] = log[-500:]
    try: r["freefall_commit"] = open(os.path.expanduser("~/bench/freefall-commit.txt")).read().strip()
    except Exception: pass
json.dump(r, open(f"{OUT}/result.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(r, ensure_ascii=False, indent=1))
PY
