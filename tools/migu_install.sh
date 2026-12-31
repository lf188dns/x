#!/data/data/com.termux/files/usr/bin/bash
# 咪咕直播源 一键安装脚本（Termux）
# 用法：
#   curl -fsSL https://gh-proxy.com/https://raw.githubusercontent.com/lf188dns/x/main/tools/migu_install.sh | bash
# 做的事：装 python -> 下载脚本 -> 配 token -> 配开机自启 -> 启动每2小时循环

MIRROR="https://gh-proxy.com/https://raw.githubusercontent.com/lf188dns/x/main/tools"
DIR="$HOME/migu"

echo "===== 咪咕直播源 一键安装 ====="

echo "[1/5] 检查 python"
if command -v python >/dev/null 2>&1; then
    echo "  已安装: $(python --version 2>&1)"
else
    echo "  未安装，开始安装（约 80-100MB，请耐心等待）"
    pkg update -y || true
    pkg install -y python || { echo "  python 安装失败，请检查网络后重试"; exit 1; }
fi

echo "[2/5] 建目录 $DIR"
mkdir -p "$DIR" || exit 1

echo "[3/5] 下载抓取脚本"
curl -fsSL -o "$DIR/migu_termux.py" "$MIRROR/migu_termux.py" || { echo "  下载 migu_termux.py 失败"; exit 1; }
curl -fsSL -o "$DIR/migu_start.sh"  "$MIRROR/migu_start.sh"  || { echo "  下载 migu_start.sh 失败"; exit 1; }
chmod +x "$DIR/migu_start.sh"

echo "[4/5] 配置 GitHub token"
if [ -s "$DIR/token.txt" ]; then
    echo "  已有 token.txt，跳过"
else
    printf "  请粘贴 GitHub token 后回车: "
    read -r TK
    if [ -z "$TK" ]; then
        echo "  token 为空，退出"
        exit 1
    fi
    echo "$TK" > "$DIR/token.txt"
fi

echo "[5/5] 配置开机自启"
mkdir -p "$HOME/.termux/boot"
if curl -fsSL -o "$HOME/.termux/boot/migu_boot.sh" "$MIRROR/migu_boot.sh"; then
    chmod +x "$HOME/.termux/boot/migu_boot.sh"
    echo "  已写入 ~/.termux/boot/migu_boot.sh"
    if [ ! -d "/data/data/com.termux.boot" ]; then
        echo "  注意：还没装 Termux:Boot 插件，开机自启不会生效（循环仍会常驻运行）"
    fi
else
    echo "  开机脚本下载失败，跳过（不影响常驻运行）"
fi

echo "启动定时循环..."
cd "$DIR" && nohup bash migu_start.sh > /dev/null 2>&1 &
sleep 3

echo
echo "===== 完成 ====="
echo "日志: tail -f $DIR/migu.log"
echo "手动跑一轮: cd $DIR && python migu_termux.py"
echo "重启后手动恢复: cd ~ && nohup bash ~/migu/migu_start.sh > /dev/null 2>&1 &"
echo "别忘了：系统设置里给 Termux 关掉电池优化"
