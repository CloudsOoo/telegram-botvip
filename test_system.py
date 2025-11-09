#!/usr/bin/env python3
"""
系统测试脚本
用于测试各个模块是否正常工作
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def test_imports():
    """测试模块导入"""
    print("🧪 测试模块导入...")

    try:
        import telegram
        print("  ✅ telegram 模块")
    except ImportError as e:
        print(f"  ❌ telegram 模块: {e}")
        return False

    try:
        import flask
        print("  ✅ flask 模块")
    except ImportError as e:
        print(f"  ❌ flask 模块: {e}")
        return False

    try:
        import sqlalchemy
        print("  ✅ sqlalchemy 模块")
    except ImportError as e:
        print(f"  ❌ sqlalchemy 模块: {e}")
        return False

    try:
        from models import init_db, get_session
        print("  ✅ models 模块")
    except ImportError as e:
        print(f"  ❌ models 模块: {e}")
        return False

    return True


def test_database():
    """测试数据库"""
    print("\n🧪 测试数据库...")

    try:
        from models import init_db, get_session, MembershipPlan, User

        # 初始化数据库
        init_db()
        print("  ✅ 数据库初始化")

        # 获取会话
        session = get_session()
        print("  ✅ 获取数据库会话")

        # 查询套餐
        plans = session.query(MembershipPlan).all()
        print(f"  ✅ 查询套餐: 共 {len(plans)} 个")

        for plan in plans:
            print(f"     • {plan.name}: ${plan.selling_price}")

        # 查询用户
        users = session.query(User).count()
        print(f"  ✅ 用户数量: {users}")

        session.close()
        return True

    except Exception as e:
        print(f"  ❌ 数据库测试失败: {e}")
        return False


def test_config():
    """测试配置"""
    print("\n🧪 测试配置...")

    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if bot_token:
        masked_token = bot_token[:10] + "..." + bot_token[-10:]
        print(f"  ✅ TELEGRAM_BOT_TOKEN: {masked_token}")
    else:
        print("  ❌ TELEGRAM_BOT_TOKEN 未设置")
        return False

    admin_ids = os.getenv('ADMIN_USER_IDS')
    if admin_ids:
        print(f"  ✅ ADMIN_USER_IDS: {admin_ids}")
    else:
        print("  ⚠️  ADMIN_USER_IDS 未设置")

    admin_username = os.getenv('ADMIN_USERNAME', 'admin')
    admin_password = os.getenv('ADMIN_PASSWORD', 'admin123')
    print(f"  ✅ 后台账户: {admin_username}")

    if admin_password == 'admin123':
        print("  ⚠️  建议修改默认密码")

    return True


def test_price_updater():
    """测试价格更新器"""
    print("\n🧪 测试价格更新器...")

    try:
        from price_updater import PriceUpdater

        updater = PriceUpdater()
        print("  ✅ 创建价格更新器")

        # 获取官方价格
        prices = updater.get_official_prices()
        if prices:
            print("  ✅ 获取官方价格:")
            for duration, price in prices.items():
                print(f"     • {duration} 个月: ${price}")
        else:
            print("  ⚠️  无法获取官方价格（使用默认值）")

        return True

    except Exception as e:
        print(f"  ❌ 价格更新器测试失败: {e}")
        return False


def test_bot_connection():
    """测试机器人连接"""
    print("\n🧪 测试机器人连接...")

    try:
        from telegram import Bot
        import asyncio

        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not bot_token:
            print("  ❌ Bot Token 未设置")
            return False

        async def check_bot():
            bot = Bot(token=bot_token)
            try:
                bot_info = await bot.get_me()
                print(f"  ✅ 机器人连接成功")
                print(f"     • 名称: {bot_info.first_name}")
                print(f"     • 用户名: @{bot_info.username}")
                print(f"     • ID: {bot_info.id}")
                return True
            except Exception as e:
                print(f"  ❌ 机器人连接失败: {e}")
                return False

        return asyncio.run(check_bot())

    except Exception as e:
        print(f"  ❌ 机器人测试失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("""
    ╔════════════════════════════════════════════════════════╗
    ║                                                        ║
    ║             🧪 系统测试工具                            ║
    ║                                                        ║
    ╚════════════════════════════════════════════════════════╝
    """)

    results = []

    # 运行测试
    results.append(("模块导入", test_imports()))
    results.append(("配置检查", test_config()))
    results.append(("数据库", test_database()))
    results.append(("价格更新器", test_price_updater()))
    results.append(("机器人连接", test_bot_connection()))

    # 统计结果
    print("\n" + "="*50)
    print("📊 测试结果汇总")
    print("="*50)

    total = len(results)
    passed = sum(1 for _, result in results if result)

    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name:12s} : {status}")

    print("="*50)
    print(f"总计: {passed}/{total} 通过")
    print("="*50)

    if passed == total:
        print("\n🎉 所有测试通过！系统可以正常使用。")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 项测试失败，请检查配置。")
        return 1


if __name__ == '__main__':
    sys.exit(main())
