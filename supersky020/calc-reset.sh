#!/bin/bash
# 每次计算器试验前：退出并等它消失 → 清掉保存的状态 → 重新打开 → 用 AX 读显示区必须是 0（不是就按 Clear 再读）→ 再退出
# 显示区读到 0 才允许启动 agent（退出码 0）；否则退出码 3，调用方不启动 agent。记录写进 $1/pre-trial.jsonl
OUT="$1"; TRIAL="$2"; AX="$RUNNER_TEMP/axread"; BID=com.apple.calculator
quit(){ osascript -e 'quit app "Calculator"' >/dev/null 2>&1; killall Calculator >/dev/null 2>&1; for i in $(seq 1 30); do pgrep -x Calculator >/dev/null || return 0; sleep 0.5; done; killall -9 Calculator >/dev/null 2>&1; sleep 1; }
disp(){ "$AX" $BID static 2>/dev/null | python3 -c "
import json,sys
try: v=json.load(sys.stdin)
except Exception: v=[]
n=lambda s:s.replace('\u200e','').replace('\u200f','').replace(',','').strip()
print(n(v[-1]) if v else 'NONE')"; }
quit
rm -rf "$HOME/Library/Saved Application State/com.apple.calculator.savedState" "$HOME/Library/Containers/com.apple.calculator/Data/Library/Saved Application State" 2>/dev/null
rm -f "$HOME/Library/Containers/com.apple.calculator/Data/Library/Preferences/com.apple.calculator.plist" "$HOME/Library/Preferences/com.apple.calculator.plist" 2>/dev/null
defaults delete com.apple.calculator >/dev/null 2>&1; killall cfprefsd >/dev/null 2>&1; sleep 1
# 启动后读不到显示区（上一轮 off 档整组预检都读成 NONE）：退出、等 2 秒、重开，最多 3 次；次数记进 attempts
ATT=0; D1=NONE
for a in 1 2 3; do
  ATT=$a
  open -a Calculator
  D1=NONE
  for i in $(seq 1 40); do sleep 0.5; D1=$(disp); [ "$D1" != NONE ] && break; done
  [ "$D1" != NONE ] && break
  echo "预检：第 $a 次启动后读不到显示区，重开" >&2
  quit; sleep 2
done
export ATT
CLEARED=false; D2=$D1
if [ "$D1" != "0" ]; then CLEARED=true; "$AX" $BID clear >/dev/null 2>&1; sleep 1; D2=$(disp); fi
quit
python3 - "$OUT" "$TRIAL" "$D1" "$D2" "$CLEARED" <<'PY'
import json,sys,os
out,trial,d1,d2,cl=sys.argv[1:]
ok = d2=="0"
# 负向自检：判官对「刚启动的计算器显示」必须判失败（期望 716）
judge_on_pre = (d2=="716")
json.dump({"type":"pre-trial","trial":int(trial),"display_after_launch":d1,"cleared_by_ax":cl=="true","display_before_agent":d2,"pre_ok":ok,"judge_says_pass_on_pre":judge_on_pre,"attempts":int(os.environ.get("ATT","1")),"order":int(os.environ.get("ORD","0")),"thinking":os.environ.get("TH","")},open(out+"/pre-trial.jsonl","w"),ensure_ascii=False)
print(open(out+"/pre-trial.jsonl").read())
sys.exit(0 if ok and not judge_on_pre else 3)
PY
