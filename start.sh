#!/bin/bash

echo "======================================"
echo "  Telegram 会员机器人启动脚本"
echo "======================================"
echo ""

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装 Python3"
    exit 1
fi

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  .env 文件不存在，正在创建..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，请编辑此文件并填入您的配置"
    echo ""
    echo "必需配置项："
    echo "  - TELEGRAM_BOT_TOKEN: 从 @BotFather 获取的机器人 Token"
    echo "  - ADMIN_USER_IDS: 管理员的 Telegram 用户 ID（逗号分隔）"
    echo ""
    read -p "是否现在编辑 .env 文件? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        ${EDITOR:-nano} .env
    else
        echo "请手动编辑 .env 文件后重新运行此脚本"
        exit 0
    fi
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔄 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖包..."
pip install -r requirements.txt -q

# 初始化数据库
echo "🗄️  初始化数据库..."
python3 -c "from models import init_db; init_db()"

echo ""
echo "======================================"
echo "  选择启动模式"
echo "======================================"
echo "1) 仅启动 Telegram 机器人"
echo "2) 仅启动后台管理系统"
echo "3) 同时启动机器人和后台（推荐）"
echo "4) 退出"
echo ""
read -p "请选择 (1-4): " choice

case $choice in
    1)
        echo ""
        echo "🤖 启动 Telegram 机器人..."
        python3 bot.py
        ;;
    2)
        echo ""
        echo "🌐 启动后台管理系统..."
        python3 app.py
        ;;
    3)
        echo ""
        echo "🚀 同时启动机器人和后台..."
        echo ""

        # 在后台启动机器人
        python3 bot.py > logs/bot.log 2>&1 &
        BOT_PID=$!
        echo "✅ 机器人已启动 (PID: $BOT_PID)"

        # 启动后台管理系统
        python3 app.py

        # 当后台管理系统退出时，也停止机器人
        kill $BOT_PID 2>/dev/null
        ;;
    4)
        echo "👋 退出"
        exit 0
        ;;
    *)
        echo "❌ 无效选择"
        exit 1
        ;;
esac
