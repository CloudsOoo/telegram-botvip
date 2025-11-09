"""
自动价格更新模块
定期检查 Telegram 官方价格并自动调整售价
"""
import os
import logging
import requests
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from models import get_session, MembershipPlan, PriceHistory, SystemConfig
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PriceUpdater:
    """价格更新器"""

    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.session = None

    def get_official_prices(self):
        """
        获取 Telegram Premium 官方价格
        注意: 这里使用环境变量中的价格作为示例
        实际应用中，可以通过爬虫或 API 获取实时价格
        """
        try:
            # 方法1: 从环境变量读取（需要手动更新）
            prices = {
                1: float(os.getenv('OFFICIAL_PRICE_1MONTH', '4.99')),
                6: float(os.getenv('OFFICIAL_PRICE_6MONTH', '24.99')),
                12: float(os.getenv('OFFICIAL_PRICE_12MONTH', '49.99'))
            }

            # 方法2: 从 Telegram 网页爬取（需要实现）
            # prices = self.scrape_telegram_prices()

            # 方法3: 从第三方 API 获取（需要实现）
            # prices = self.fetch_from_api()

            logger.info(f"✅ 获取官方价格成功: {prices}")
            return prices

        except Exception as e:
            logger.error(f"❌ 获取官方价格失败: {e}")
            return None

    def scrape_telegram_prices(self):
        """
        从 Telegram 官网爬取价格
        这是一个示例实现，需要根据实际网页结构调整
        """
        try:
            # Telegram Premium 页面
            url = "https://telegram.org/premium"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                logger.error(f"访问 Telegram 官网失败: {response.status_code}")
                return None

            # 这里需要根据实际网页结构解析价格
            # 示例代码（需要根据实际情况修改）:
            # from bs4 import BeautifulSoup
            # soup = BeautifulSoup(response.text, 'html.parser')
            # price_elements = soup.find_all(class_='price')
            # ...

            # 临时返回固定价格
            return {
                1: 4.99,
                6: 24.99,
                12: 49.99
            }

        except Exception as e:
            logger.error(f"爬取价格失败: {e}")
            return None

    def update_prices(self):
        """更新所有套餐价格"""
        logger.info("🔄 开始检查价格更新...")

        session = get_session()
        try:
            # 检查是否启用自动更新
            config = session.query(SystemConfig).filter_by(key='auto_price_update').first()
            if config and config.value.lower() != 'true':
                logger.info("⏸️ 自动价格更新已禁用")
                return

            # 获取官方价格
            official_prices = self.get_official_prices()
            if not official_prices:
                logger.warning("⚠️ 无法获取官方价格，跳过本次更新")
                return

            # 获取默认加价百分比
            markup_config = session.query(SystemConfig).filter_by(key='default_markup_percent').first()
            default_markup = float(markup_config.value) if markup_config else 20.0

            # 更新各个套餐
            plans = session.query(MembershipPlan).filter_by(is_active=True).all()
            updated_count = 0

            for plan in plans:
                duration = plan.duration_months
                if duration not in official_prices:
                    continue

                new_official_price = official_prices[duration]

                # 检查价格是否变化
                if abs(plan.official_price - new_official_price) < 0.01:
                    logger.info(f"✓ {plan.name} 价格无变化: ${new_official_price:.2f}")
                    continue

                # 记录旧价格
                old_official_price = plan.official_price
                old_selling_price = plan.selling_price

                # 更新价格
                plan.official_price = new_official_price

                # 根据加价百分比计算新售价
                markup_percent = plan.markup_percent or default_markup
                plan.selling_price = round(new_official_price * (1 + markup_percent / 100), 2)

                # 更新时间
                plan.updated_at = datetime.now()

                # 记录价格历史
                history = PriceHistory(
                    plan_id=plan.id,
                    official_price=new_official_price,
                    cost_price=plan.cost_price,
                    selling_price=plan.selling_price,
                    changed_reason=f"官方价格变更: ${old_official_price:.2f} -> ${new_official_price:.2f}"
                )
                session.add(history)

                logger.info(
                    f"📈 {plan.name} 价格已更新:\n"
                    f"   官方价: ${old_official_price:.2f} -> ${new_official_price:.2f}\n"
                    f"   售价: ${old_selling_price:.2f} -> ${plan.selling_price:.2f}"
                )

                updated_count += 1

            session.commit()

            if updated_count > 0:
                logger.info(f"✅ 价格更新完成，共更新 {updated_count} 个套餐")
            else:
                logger.info("✅ 价格检查完成，所有价格均未变化")

        except Exception as e:
            logger.error(f"❌ 更新价格时出错: {e}")
            session.rollback()
        finally:
            session.close()

    def manual_update_price(self, plan_id: int, official_price: float = None,
                           cost_price: float = None, selling_price: float = None):
        """
        手动更新单个套餐价格

        Args:
            plan_id: 套餐ID
            official_price: 官方价格（可选）
            cost_price: 成本价格（可选）
            selling_price: 售价（可选）
        """
        session = get_session()
        try:
            plan = session.query(MembershipPlan).filter_by(id=plan_id).first()
            if not plan:
                logger.error(f"❌ 套餐不存在: {plan_id}")
                return False

            changed_fields = []

            if official_price is not None:
                old_price = plan.official_price
                plan.official_price = official_price
                changed_fields.append(f"官方价: ${old_price:.2f} -> ${official_price:.2f}")

            if cost_price is not None:
                old_price = plan.cost_price
                plan.cost_price = cost_price
                changed_fields.append(f"成本价: ${old_price:.2f} -> ${cost_price:.2f}")

            if selling_price is not None:
                old_price = plan.selling_price
                plan.selling_price = selling_price
                changed_fields.append(f"售价: ${old_price:.2f} -> ${selling_price:.2f}")

            if changed_fields:
                plan.updated_at = datetime.now()

                # 记录历史
                history = PriceHistory(
                    plan_id=plan.id,
                    official_price=plan.official_price,
                    cost_price=plan.cost_price,
                    selling_price=plan.selling_price,
                    changed_reason=f"手动更新: {', '.join(changed_fields)}"
                )
                session.add(history)
                session.commit()

                logger.info(f"✅ {plan.name} 价格已手动更新: {', '.join(changed_fields)}")
                return True
            else:
                logger.info("⚠️ 没有价格变更")
                return False

        except Exception as e:
            logger.error(f"❌ 手动更新价格失败: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def start_scheduler(self, interval_hours=1):
        """
        启动定时任务

        Args:
            interval_hours: 检查间隔（小时）
        """
        # 立即执行一次
        self.update_prices()

        # 添加定时任务
        self.scheduler.add_job(
            self.update_prices,
            'interval',
            hours=interval_hours,
            id='price_update_job',
            replace_existing=True
        )

        self.scheduler.start()
        logger.info(f"⏰ 价格更新定时任务已启动，每 {interval_hours} 小时检查一次")

    def stop_scheduler(self):
        """停止定时任务"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("⏹️ 价格更新定时任务已停止")


# 全局价格更新器实例
price_updater = PriceUpdater()


def start_price_updater():
    """启动价格更新器"""
    # 从环境变量获取检查间隔（秒）
    interval_seconds = int(os.getenv('PRICE_CHECK_INTERVAL', '3600'))
    interval_hours = interval_seconds / 3600

    price_updater.start_scheduler(interval_hours=interval_hours)


if __name__ == '__main__':
    from models import init_db

    # 初始化数据库
    init_db()

    # 测试价格更新
    print("🧪 测试价格更新功能...")
    price_updater.update_prices()

    # 启动定时任务
    print("\n⏰ 启动定时任务...")
    start_price_updater()

    # 保持运行
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 停止价格更新器...")
        price_updater.stop_scheduler()
