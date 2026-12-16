#!/usr/bin/env python3
"""读 focusprobe 的采样 JSONL：最前应用 bundle id 与起跑时一致、鼠标坐标与起跑时一致（容差 0 px）才算零变化。
用法：focus_check.py samples.jsonl [--fallbacks N] [--system-input N]   退出码 0=零变化 1=有变化
违规原因：front=最前应用被切换（附切到了谁、第几毫秒）；mouse=鼠标移动；前台兜底 N 次>0 时在原因里单列。"""
import json, sys
a = sys.argv[1:]
rows = []
for l in open(a[0]):
    try: rows.append(json.loads(l))
    except Exception: pass
fb = int(a[a.index("--fallbacks") + 1]) if "--fallbacks" in a else 0
si = int(a[a.index("--system-input") + 1]) if "--system-input" in a else 0
if not rows:
    print(json.dumps({"samples": 0, "zero_change": False, "causes": ["没有采样"]}, ensure_ascii=False)); sys.exit(1)
f0, x0, y0 = rows[0]["front"], rows[0]["x"], rows[0]["y"]
front_changes, mouse_changes = [], []
last_f, last_m = f0, (x0, y0)
for r in rows[1:]:
    if r["front"] != last_f:
        front_changes.append({"t": r["t"], "from": last_f, "to": r["front"]}); last_f = r["front"]
    if (r["x"], r["y"]) != last_m:
        mouse_changes.append({"t": r["t"], "from": list(last_m), "to": [r["x"], r["y"]]}); last_m = (r["x"], r["y"])
causes = []
if front_changes:
    causes.append("最前应用切换 %d 次（%s）" % (len(front_changes), " → ".join([f0] + [c["to"] for c in front_changes][:4])))
if mouse_changes: causes.append("鼠标移动 %d 次（首次在 %d ms）" % (len(mouse_changes), mouse_changes[0]["t"]))
if fb > 0: causes.append("前台兜底 %d 次" % fb)
if si > 0: causes.append("使用了系统输入 %d 次" % si)
ls_diff = sum(1 for r in rows if r.get("ls") and r["ls"] != r["front"])
res = {"samples": len(rows), "duration_ms": rows[-1]["t"], "start_front": f0, "start_mouse": [x0, y0], "front_changes": front_changes[:10], "mouse_changes": mouse_changes[:10],
       "ls_vs_nsworkspace_mismatch": ls_diff, "nil_front_samples": sum(1 for r in rows if r["front"] == "nil"),
       "zero_change": not front_changes and not mouse_changes, "causes": causes}
print(json.dumps(res, ensure_ascii=False))
sys.exit(0 if res["zero_change"] else 1)
