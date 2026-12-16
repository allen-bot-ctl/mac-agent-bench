#!/bin/bash
# 只在 GitHub 一次性托管 macOS 虚拟机里运行：给指定的可执行文件授予辅助功能（和 grant.sh 同样的 sudo sqlite3 写 TCC.db 做法）
# 用法：grant-ax.sh 路径...
set -eu
NOW=$(date +%s)
SYS="/Library/Application Support/com.apple.TCC/TCC.db"; USR="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
for svc in kTCCServiceAccessibility; do
  for db in "$SYS" "$USR"; do
    for p in "$@"; do sudo sqlite3 "$db" "INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,flags,last_modified) VALUES ('$svc','$p',1,2,4,1,NULL,0,$NOW);"; done
  done
done
sudo killall tccd 2>/dev/null || true
echo "granted AX to $# paths"
