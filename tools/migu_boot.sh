#!/data/data/com.termux/files/usr/bin/sh
# Termux:Boot 开机自启脚本
# 安装位置：~/.termux/boot/migu_boot.sh （必须在这个目录，且 chmod +x）

export HOME=/data/data/com.termux/files/home
export PATH=/data/data/com.termux/files/usr/bin:/data/data/com.termux/files/usr/bin/applets:$PATH
export PREFIX=/data/data/com.termux/files/usr
export TMPDIR=/data/data/com.termux/files/usr/tmp

LOG="$HOME/migu/migu.log"

# 等系统把网络、存储都准备好再干活
sleep 25

cd "$HOME/migu" || {
    echo "[开机] 找不到 $HOME/migu 目录 $(date)" >> "$LOG"
    exit 0
}

echo "=== 开机自启 $(date) ===" >> "$LOG"

# migu_start.sh 自带防重复，开机时如果循环还在就直接跳过
/data/data/com.termux/files/usr/bin/bash "$HOME/migu/migu_start.sh" > /dev/null 2>&1 &
