#!/usr/bin/env python3
"""CONTRACT 0.2.2 §2-②：一个 Impress job 跑完后打印耗时中位数，并写进 $GITHUB_STEP_SUMMARY。
用法：bench_median.py OUT_ROOT MACHINE   （OUT_ROOT 下是 trial-*/result.json，trial_summary.py 的产物；MACHINE = macos-26 | macos-15 | macos-15-intel）
口径：取 result.json 的 totalMs（SuperSky 自己计的运行总时长）；只统计 success=true；偶数个取中间两个的平均；失败次数的耗时列在 failed_ms，不进中位数。"""
import glob, json, os, sys

MACHINES = ("macos-26", "macos-15", "macos-15-intel")


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def collect(root):
    ok, bad = [], []
    def num(p):
        m = os.path.basename(os.path.dirname(p)).rsplit("-", 1)[-1]
        return int(m) if m.isdigit() else 0
    for p in sorted(glob.glob(os.path.join(root, "trial-*", "result.json")), key=num):
        try:
            r = json.load(open(p))
        except Exception:
            continue
        ms = r.get("totalMs")
        if not isinstance(ms, (int, float)):
            continue
        (ok if r.get("success") is True else bad).append(int(ms))
    return ok, bad


def fmt(x):
    if x is None:
        return "NA"
    return str(int(x)) if float(x).is_integer() else "%.1f" % x


def line(machine, ok, bad):
    return "BENCH_MEDIAN machine=%s n=%d median_ms=%s all_ms=[%s] failed_ms=[%s]" % (machine, len(ok), fmt(median(ok)), ",".join(map(str, ok)), ",".join(map(str, bad)))


def main():
    root, machine = sys.argv[1], sys.argv[2]
    if machine not in MACHINES:
        print("bench_median: unknown machine %r (want one of %s)" % (machine, ", ".join(MACHINES)), file=sys.stderr)
        sys.exit(2)
    ok, bad = collect(root)
    s = line(machine, ok, bad)
    print(s)
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a") as f:
            f.write("\n" + s + "\n")


if __name__ == "__main__":
    main()
