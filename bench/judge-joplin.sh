#!/bin/bash
# 判官：读 Joplin 本地数据库里的笔记
sleep 3
for d in "$HOME/.config/joplin-desktop" "$HOME/Library/Application Support/Joplin" "$HOME/Library/Application Support/joplin-desktop"; do
  [ -f "$d/database.sqlite" ] && sqlite3 "$d/database.sqlite" "select title || ' | ' || body from notes"
done > /tmp/joplin-notes.txt 2>&1
head -c 2000 /tmp/joplin-notes.txt
grep -q "Hello Bench 2026" /tmp/joplin-notes.txt && echo BENCH_OK
