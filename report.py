import json, glob, statistics, collections, re
RUNS = {"calc": "49710909686", "textedit": "49710920325", "electron": "49713295723", "finder": "49710958037"}
NAMES = {"calc": "T1 计算器 587+129", "textedit": "T2 文本编辑输入 Hello Bench 2026", "electron": "T3 Joplin（Electron）新建笔记写 Hello Bench 2026", "finder": "T4 访达桌面新建 bench-folder"}
URL = "https://github.com/allen-bot-ctl/mac-agent-bench/actions/runs/"
rows = []
for f in glob.glob("/workspace/projects/mac-agent-bench/agg/*/*/result.json"):
    r = json.load(open(f))
    try:
        m = re.findall(r"result: ([^\n]*)", open(f.replace("result.json", "agent.log"), errors="replace").read()); r["ff_result"] = m[-1] if m else ""
    except Exception: r["ff_result"] = ""
    rows.append(r)
def cost(r):
    pt = r.get("prompt_tokens") or 0; hit = r.get("cache_hit_tokens") or 0; ct = r.get("completion_tokens") or 0
    return ((pt - hit) * 2 + hit * 0.04 + ct * 8) / 1e6
def ffres(r):
    return re.sub(r"\s*\[.*", "", r.get("ff_result") or "")[:60]
out = []
tot = 0
for t in ["calc", "textedit", "electron", "finder"]:
    out.append(f"\n### {NAMES[t]}（运行：{URL}{RUNS[t]}）\n")
    out.append("| 选手 | 成功率 | 每次耗时（秒，按轮次 1–5） | 中位数 | 每次模型调用数 | 每次 token（输入/输出） | 每次估算费用（元） | 结束状态 |")
    out.append("|---|---|---|---|---|---|---|---|")
    for c in ["supersky", "freefall"]:
        rs = sorted([r for r in rows if r["task"] == t and r["contestant"] == c], key=lambda r: r["rep"])
        if not rs:
            out.append(f"| {c} | 未完成 | | | | | | |"); continue
        k = sum(1 for r in rs if r["success"])
        secs = " / ".join(f"{r['wall_s']}{'✓' if r['success'] else '✗'}" for r in rs)
        med = round(statistics.median([r["wall_s"] for r in rs]), 1)
        calls = " / ".join(str(r.get("model_calls")) for r in rs)
        toks = " / ".join(f"{r.get('prompt_tokens',0)}/{r.get('completion_tokens',0)}" for r in rs)
        cs = [cost(r) for r in rs]; tot += sum(cs)
        costs = " / ".join(f"{x:.3f}" for x in cs)
        if c == "supersky":
            st = "; ".join(sorted({f"{r.get('agent_status')}: {(r.get('agent_reason') or '')[:40]}" for r in rs}))[:300]
        else:
            st = "; ".join(sorted({ffres(r) for r in rs}))[:300]
        name = "SuperSky 0.1.2" if c == "supersky" else "freefall"
        out.append(f"| {name} | {k}/{len(rs)} | {secs} | {med} | {calls} | {toks} | {costs} | {st.replace('|','/')} |")
print("\n".join(out))
print(f"\nTOTAL_COST={tot:.2f}")
json.dump(rows, open("/workspace/projects/mac-agent-bench/agg/all.json", "w"), ensure_ascii=False, indent=1)
