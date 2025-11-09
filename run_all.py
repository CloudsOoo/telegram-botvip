#!/usr/bin/env python3
"""
同时启动机器人和后台管理系统的主程序
"""
import os
import sys
import threading
import logging
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_bot():
    """运行 Telegram 机器人"""
    try:
        logger.info("🤖 启动 Telegram 机器人...")
        from bot import main
        main()
    except Exception as e:
        logger.error(f"❌ 机器人启动失败: {e}")
        sys.exit(1)


def run_web():
    """运行 Web 后台"""
    try:
        logger.info("🌐 启动后台管理系统...")
        from app import main
        main()
    except Exception as e:
        logger.error(f"❌ 后台启动失败: {e}")
        sys.exit(1)


def main():
    """主函数"""
    print("""
    ╔════════════════════════════════════════════════════════╗
    ║                                                        ║
    ║   🤖 Telegram Premium 会员自动开通系统                 ║
    ║                                                        ║
    ║   功能：                                               ║
    ║   • Telegram 机器人自动接单                           ║
    ║   • 后台管理系统                                       ║
    ║   • 自动价格调整                                       ║
    ║   • 成本利润可视化                                     ║
    ║                                                        ║
    ╚════════════════════════════════════════════════════════╝
    """)

    # 检查必需的环境变量
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not bot_token:
        logger.error("❌ 未设置 TELEGRAM_BOT_TOKEN，请检查 .env 文件")
        print("\n请按照以下步骤配置：")
        print("1. 复制 .env.example 为 .env")
        print("2. 在 .env 中设置 TELEGRAM_BOT_TOKEN")
        print("3. 重新运行此程序\n")
        sys.exit(1)

    admin_ids = os.getenv('ADMIN_USER_IDS')
    if not admin_ids:
        logger.warning("⚠️  未设置 ADMIN_USER_IDS，管理功能将无法使用")

    # 初始化数据库
    try:
        logger.info("🗄️  初始化数据库...")
        from models import init_db
        init_db()
        logger.info("✅ 数据库初始化完成")
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")
        sys.exit(1)

    # 创建日志目录
    os.makedirs('logs', exist_ok=True)

    print("\n" + "="*50)
    print("🚀 系统启动中...")
    print("="*50 + "\n")

    # 在单独的线程中运行机器人
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()

    # 给机器人一些启动时间
    import time
    time.sleep(2)

    # 在主线程中运行 Web 后台
    try:
        run_web()
    except KeyboardInterrupt:
        print("\n\n👋 正在关闭系统...")
        logger.info("收到退出信号")
        sys.exit(0)


if __name__ == '__main__':
    main()
