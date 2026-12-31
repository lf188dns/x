#!/data/data/com.termux/files/usr/bin/bash
# 咪咕直播源 定时更新循环（Termux）
# 用法：bash migu_start.sh &   或  nohup bash migu_start.sh > /dev/null 2>&1 &
# 自带防重复：已有循环在跑时直接退出，不会同时开两个

cd "$(dirname "$0")" || exit 1

PY=/data/data/com.termux/files/usr/bin/python
[ -x "$PY" ] || PY=python

# 防重复启动：pid 文件里的进程还活着就不再起新的
PIDF="$(pwd)/migu.pid"
if [ -f "$PIDF" ]; then
    OLD=$(cat "$PIDF" 2>/dev/null)
    if [ -n "$OLD" ] && kill -0 "$OLD" 2>/dev/null; then
        echo "[跳过] 已有循环在运行 (pid $OLD) $(date)" >> migu.log
        exit 0
    fi
fi
echo $$ > "$PIDF"

command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock

echo "=== 咪咕定时任务启动 $(date) ===" >> migu.log

while true; do
    "$PY" migu_termux.py
    rc=$?
    echo "[循环] 本次退出码 $rc，等待 2 小时 $(date)" >> migu.log
    sleep 7200
done
