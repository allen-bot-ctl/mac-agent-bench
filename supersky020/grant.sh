#!/bin/bash
# 只在 GitHub 一次性托管 macOS 虚拟机里运行：给 SuperSky、内置 cua-driver 与判分程序授予辅助功能 + 屏幕录制
# （做法与 mac-agent-bench 探测 run 49708792661 相同：sudo sqlite3 写两份 TCC.db + ScreenCaptureApprovals.plist）
set -eu
APP="$1"; JUDGE="$2"
BID=com.allen-bot-ctl.super-sky
CLIENTS_PATH="/bin/bash /usr/bin/osascript $APP/Contents/MacOS/SuperSky $JUDGE"
for f in $(find "$APP/Contents" -type f -perm +111 \( -path '*cua-driver*' -o -path '*Helper*' \) 2>/dev/null | head -40); do CLIENTS_PATH="$CLIENTS_PATH $f"; done
NOW=$(date +%s)
SYS="/Library/Application Support/com.apple.TCC/TCC.db"; USR="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
APR="$HOME/Library/Group Containers/group.com.apple.replayd/ScreenCaptureApprovals.plist"; mkdir -p "$(dirname "$APR")"
for svc in kTCCServiceAccessibility kTCCServiceScreenCapture kTCCServiceListenEvent kTCCServicePostEvent; do
  for db in "$SYS" "$USR"; do
    sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$BID',0,2,4,1,NULL,0,$NOW);"
    for p in $CLIENTS_PATH; do sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$p',1,2,4,1,NULL,0,$NOW);"; done
  done
done
for b in $BID $CLIENTS_PATH; do
  defaults write "$APR" "$b" -dict kScreenCaptureApprovalLastAlerted -date "3024-01-01 00:00:00 +0000" kScreenCaptureApprovalLastUsed -date "3024-01-01 00:00:00 +0000"
done
killall -HUP replayd 2>/dev/null || true
sudo killall tccd 2>/dev/null || true
defaults write com.apple.TextEdit NSShowAppCentricOpenPanelInsteadOfUntitledFile -bool false
echo "granted: $(echo $CLIENTS_PATH | wc -w | tr -d ' ') paths + $BID"
