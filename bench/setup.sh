#!/bin/bash
# 准备选手和授权（只在 GitHub 一次性虚拟机里运行）
set -eu
C="$1"; TASKID="${2:-calc}"
mkdir -p "$HOME/bench"
swiftc -O bench/AxRead.swift -o "$HOME/bench/axread"
CLIENTS_BUNDLE=""; CLIENTS_PATH="/bin/bash /usr/bin/osascript"
if [ "$C" = supersky ]; then
  curl -sSL -o /tmp/ss.zip https://github.com/allen-bot-ctl/super-sky-releases/releases/download/v0.1.2/SuperSky-0.1.2-mac-arm64.zip
  ditto -x -k /tmp/ss.zip "$HOME/bench/"
  CLIENTS_BUNDLE="com.allen-bot-ctl.super-sky"
  CLIENTS_PATH="$CLIENTS_PATH $HOME/bench/SuperSky.app/Contents/MacOS/SuperSky"
  for f in $(find "$HOME/bench/SuperSky.app/Contents/Resources/app.asar.unpacked" -type f -perm +111 2>/dev/null | head -20); do CLIENTS_PATH="$CLIENTS_PATH $f"; done
else
  git clone -q https://github.com/walidboulanouar/freefall /tmp/freefall
  git -C /tmp/freefall rev-parse HEAD > "$HOME/bench/freefall-commit.txt"
  python3 -m pip install -q /tmp/freefall
  PY=$(python3 -c 'import sys,os;print(os.path.realpath(sys.executable))')
  CLIENTS_PATH="$CLIENTS_PATH $PY $(which python3)"
  CLIENTS_BUNDLE="org.python.python"
fi
NOW=$(date +%s)
SYS="/Library/Application Support/com.apple.TCC/TCC.db"; USR="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
APR="$HOME/Library/Group Containers/group.com.apple.replayd/ScreenCaptureApprovals.plist"; mkdir -p "$(dirname "$APR")"
for svc in kTCCServiceAccessibility kTCCServiceScreenCapture kTCCServiceListenEvent kTCCServicePostEvent; do
  for db in "$SYS" "$USR"; do
    for b in $CLIENTS_BUNDLE; do sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$b',0,2,4,1,NULL,0,$NOW);"; done
    for p in $CLIENTS_PATH; do sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$p',1,2,4,1,NULL,0,$NOW);"; done
  done
done
for b in $CLIENTS_BUNDLE $CLIENTS_PATH; do
  defaults write "$APR" "$b" -dict kScreenCaptureApprovalLastAlerted -date "3024-01-01 00:00:00 +0000" kScreenCaptureApprovalLastUsed -date "3024-01-01 00:00:00 +0000"
done
killall -HUP replayd 2>/dev/null || true
sudo killall tccd 2>/dev/null || true
defaults write com.apple.TextEdit NSShowAppCentricOpenPanelInsteadOfUntitledFile -bool false
if [ "$TASKID" = electron ]; then
  brew install --cask --no-quarantine joplin >/dev/null 2>&1 || brew install --cask joplin
  /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f /Applications/Joplin.app || true
  open /Applications/Joplin.app || true; sleep 20; osascript -e "quit app \"Joplin\"" || true; sleep 3; killall Joplin 2>/dev/null || true
fi
echo "granted: $CLIENTS_BUNDLE $CLIENTS_PATH"
