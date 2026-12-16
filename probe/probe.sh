#!/bin/bash
# 探测 GitHub 托管 macOS runner 能否授予辅助功能和屏幕录制
set -u
OUT="$PWD/out"; mkdir -p "$OUT"
R="$OUT/report.md"; J="$OUT/kv.txt"; : > "$J"
kv(){ echo "$1=$2" >> "$J"; echo "- **$1**: $2" >> "$R"; }
echo "## $(sw_vers -productVersion) $(uname -m)" > "$R"
kv os "$(sw_vers -productName) $(sw_vers -productVersion) $(sw_vers -buildVersion)"
kv arch "$(uname -m)"
kv sip "$(csrutil status 2>&1 | tr '\n' ' ')"
kv console_user "$(stat -f %Su /dev/console)"
kv whoami "$(whoami) uid=$(id -u)"
kv windowserver "$(pgrep -x WindowServer >/dev/null && echo yes || echo no)"
kv loginwindow "$(pgrep -x loginwindow >/dev/null && echo yes || echo no)"
kv gui_domain "$(launchctl print gui/$(id -u) >/dev/null 2>&1 && echo ok || echo missing)"
kv sudo_nopass "$(sudo -n true 2>/dev/null && echo yes || echo no)"

blackcheck(){
  local f="$1"; [ -s "$f" ] || { echo "nofile"; return; }
  sips -s format bmp "$f" --out /tmp/bc.bmp >/dev/null 2>&1 || { echo "sipsfail"; return; }
  python3 - /tmp/bc.bmp <<'PY'
import sys,struct
b=open(sys.argv[1],'rb').read(); off=struct.unpack('<I',b[10:14])[0]; d=b[off:]
step=max(1,len(d)//200000); s=d[::step]
print(round(sum(s)/len(s),1), "nonzero_frac=%.3f"%(sum(1 for x in s if x)/len(s)))
PY
}
screencapture -x "$OUT/bash-shot.png"; kv bash_screencapture_rc "$?"
kv bash_shot_mean "$(blackcheck "$OUT/bash-shot.png")"

swiftc -O probe/TccProbe.swift -o /tmp/TccProbe 2>"$OUT/swiftc.log"; kv swiftc_rc "$?"
kv bin_from_bash "$(/tmp/TccProbe /tmp/binprobe 2>&1)"
APP=/tmp/BenchProbe.app; BID=com.allen-bot-ctl.super-sky-bench
mkdir -p $APP/Contents/MacOS; cp /tmp/TccProbe $APP/Contents/MacOS/BenchProbe
cat > $APP/Contents/Info.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleIdentifier</key><string>$BID</string><key>CFBundleExecutable</key><string>BenchProbe</string><key>CFBundleName</key><string>BenchProbe</string><key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/></dict></plist>
EOF
codesign -s - -f --identifier $BID $APP 2>>"$OUT/swiftc.log"
# 不在授权前运行（会弹出系统授权框挡住屏幕）
APR="$HOME/Library/Group Containers/group.com.apple.replayd/ScreenCaptureApprovals.plist"
mkdir -p "$(dirname "$APR")"
defaults write "$APR" "$BID" -dict kScreenCaptureApprovalLastAlerted -date "3024-01-01 00:00:00 +0000" kScreenCaptureApprovalLastUsed -date "3024-01-01 00:00:00 +0000"
killall -HUP replayd >/dev/null 2>&1 || true
kv sc_approval_plist "$(defaults read "$APR" "$BID" 2>&1 | tr '\n' ' ')"

REQ=$(codesign -dr - $APP 2>&1 | sed -n 's/^designated => //p')
HEX=""
if [ -n "$REQ" ] && echo "$REQ" | csreq -r- -b /tmp/csreq.bin 2>/dev/null; then HEX=$(xxd -p /tmp/csreq.bin | tr -d '\n'); fi
kv csreq "$REQ"
NOW=$(date +%s)
if [ -n "$HEX" ]; then CS="X'$HEX'"; else CS="NULL"; fi
tccins(){
  local db="$1" svc="$2"
  local cols=$(sudo sqlite3 "$db" "PRAGMA table_info(access);" 2>&1 | cut -d'|' -f2 | tr '\n' ' ')
  local o; o=$(sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$BID',0,2,4,1,$CS,0,$NOW);" 2>&1); local rc=$?
  local chk=$(sudo sqlite3 "$db" "SELECT auth_value FROM access WHERE client='$BID' AND service='$svc';" 2>&1)
  echo "rc=$rc readback=$chk err=$(echo $o|head -c 160) cols=[$cols]"
}
SYS="/Library/Application Support/com.apple.TCC/TCC.db"; USR="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
kv tcc_sys_ax "$(tccins "$SYS" kTCCServiceAccessibility)"
kv tcc_sys_sc "$(tccins "$SYS" kTCCServiceScreenCapture)"
kv tcc_usr_ax "$(tccins "$USR" kTCCServiceAccessibility)"
kv tcc_usr_sc "$(tccins "$USR" kTCCServiceScreenCapture)"
kv tcc_existing_bash "$(sudo sqlite3 "$SYS" "SELECT service,client,auth_value FROM access WHERE client LIKE '%bash%' OR client LIKE '%osascript%';" 2>&1 | tr '\n' ' ')"
sudo killall tccd 2>/dev/null; sleep 2
open -W -n $APP --args /tmp/app-after; sleep 1
kv app_after_grant "$(cat /tmp/app-after.json 2>/dev/null)"
kv app_shot_mean "$(blackcheck /tmp/app-after.png)"
cp /tmp/app-after.png "$OUT/app-shot.png" 2>/dev/null

killall UserNotificationCenter 2>/dev/null
open -a Calculator; sleep 4
osascript -e 'tell application "Calculator" to activate'; sleep 2
kv calc_windows "$(osascript -e 'tell application "System Events" to tell process "Calculator" to get name of every window' 2>&1 | head -c 200)"
kv calc_ui_count "$(osascript -e 'tell application "System Events" to tell process "Calculator" to count (entire contents of window 1)' 2>&1 | head -c 200)"
osascript -e 'tell application "System Events" to tell process "Calculator" to set frontmost to true'
osascript -e 'tell application "System Events" to keystroke "c" using {}' >/dev/null 2>&1
osascript -e 'tell application "System Events" to keystroke "587+129="' 2>&1; sleep 1
cat > /tmp/readcalc.applescript <<'AS'
tell application "System Events" to tell process "Calculator"
  set out to {}
  repeat with e in (entire contents of window 1)
    try
      if role of e is "AXStaticText" then set end of out to (value of e as text)
    end try
  end repeat
  return out
end tell
AS
kv calc_static_texts "$(osascript /tmp/readcalc.applescript 2>&1 | head -c 300)"
screencapture -x "$OUT/calc-shot.png"
kv calc_shot_mean "$(blackcheck "$OUT/calc-shot.png")"

python3 - "$J" > "$OUT/result.json" <<'PY'
import sys,json
d={}
for l in open(sys.argv[1]):
    k,_,v=l.rstrip('\n').partition('='); d[k]=v
print(json.dumps(d,ensure_ascii=False,indent=1))
PY
