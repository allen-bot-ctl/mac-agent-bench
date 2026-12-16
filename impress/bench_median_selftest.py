#!/usr/bin/env python3
"""bench_median.py 自检：奇数/偶数个成功、失败不进中位数、缺 totalMs 跳过、写入 GITHUB_STEP_SUMMARY。用法：bench_median_selftest.py"""
import json, os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import bench_median as B

assert B.median([3, 1, 2]) == 2
assert B.median([125600, 133400, 155000, 194600]) == 144200
assert B.median([]) is None

with tempfile.TemporaryDirectory() as d:
    rows = [(True, 155000), (True, 125600), (False, 600000), (True, 194600), (True, 133400), (True, None)]
    for i, (s, ms) in enumerate(rows, 1):
        os.makedirs(os.path.join(d, "trial-%d" % i))
        json.dump({"success": s, "totalMs": ms}, open(os.path.join(d, "trial-%d" % i, "result.json"), "w"))
    summ = os.path.join(d, "summary.md")
    out = subprocess.run([sys.executable, os.path.join(here, "bench_median.py"), d, "macos-15"], capture_output=True, text=True, env={**os.environ, "GITHUB_STEP_SUMMARY": summ}).stdout.strip()
    want = "BENCH_MEDIAN machine=macos-15 n=4 median_ms=144200 all_ms=[155000,125600,194600,133400] failed_ms=[600000]"
    assert out == want, out
    assert want in open(summ).read()
    bad = subprocess.run([sys.executable, os.path.join(here, "bench_median.py"), d, "ubuntu"], capture_output=True, text=True)
    assert bad.returncode == 2
print("bench_median selftest ok")
