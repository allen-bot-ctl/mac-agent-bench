#!/usr/bin/env python3
"""判官自检：good 必须成功；每个负例必须失败且完成度符合预期。用法：selftest.py 夹具目录 [LO 转出的 odp ...]"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import judge_odp as J
d = sys.argv[1]
exp = {  # 文件 -> (success, completeness)
    "good.odp": (True, 1.0), "neg-2-pages.odp": (False, 0.5), "neg-4-pages.odp": (False, 0.75),
    "neg-wrong-title.odp": (False, 0.75), "neg-missing-number.odp": (False, 0.75), "neg-number-substring.odp": (False, 0.75),
    "neg-empty-body-p4.odp": (False, 0.75), "neg-no-title-class.odp": (False, 0.25), "neg-not-zip.odp": (False, 0.0), "neg-bad-xml.odp": (False, 0.0),
}
bad = 0
rows = []
for f, (succ, comp) in exp.items():
    r = J.judge(os.path.join(d, f))
    ok = r["success"] == succ and abs(r["completeness"] - comp) < 1e-9
    bad += 0 if ok else 1
    rows.append({"file": f, "pass": ok, "success": r["success"], "completeness": r["completeness"], "pages": r["pages"], "reasons": r["reasons"]})
# completed=false 时即使 4/4 也不算成功；没保存（mtime 早于起跑）不算成功
r = J.judge(os.path.join(d, "good.odp"), completed=False)
ok = (not r["success"]) and r["completeness"] == 1.0; bad += 0 if ok else 1; rows.append({"file": "good.odp completed=false", "pass": ok})
r = J.judge(os.path.join(d, "good.odp"), started=os.path.getmtime(os.path.join(d, "good.odp")) + 100)
ok = (not r["success"]) and r["completeness"] == 1.0; bad += 0 if ok else 1; rows.append({"file": "good.odp stale", "pass": ok})
for extra in sys.argv[2:]:  # LibreOffice 自己存出来的文件：必须判成功
    r = J.judge(extra)
    ok = r["success"]; bad += 0 if ok else 1
    rows.append({"file": "LO:" + os.path.basename(extra), "pass": ok, "pages": r["pages"], "titles": r["titles"], "reasons": r["reasons"]})
for x in rows: print(json.dumps(x, ensure_ascii=False))
print("SELFTEST", "PASS" if bad == 0 else "FAIL(%d)" % bad)
sys.exit(1 if bad else 0)
