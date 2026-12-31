#!/data/data/com.termux/files/usr/bin/bash
# 咪咕直播源 定时更新循环（Termux）
# 用法：bash migu_start.sh &   或  nohup bash migu_start.sh &

cd "$(dirname "$0")" || exit 1

# 保持 CPU 唤醒，防止安卓休眠时被杀
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock

echo "=== 咪咕定时任务启动 $(date) ===" >> migu.log

while true; do
    python migu_termux.py
    rc=$?
    echo "[循环] 本次退出码 $rc，等待 2 小时 $(date)" >> migu.log
    sleep 7200
done
