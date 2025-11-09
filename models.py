from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

Base = declarative_base()

class User(Base):
    """用户表"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(String(100), unique=True, nullable=False)
    username = Column(String(100))
    first_name = Column(String(100))
    last_name = Column(String(100))
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)

    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username={self.username})>"


class MembershipPlan(Base):
    """会员套餐表"""
    __tablename__ = 'membership_plans'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)  # 例如: "1个月", "6个月", "12个月"
    duration_months = Column(Integer, nullable=False)
    official_price = Column(Float, nullable=False)  # 官方价格
    cost_price = Column(Float, nullable=False)  # 成本价
    selling_price = Column(Float, nullable=False)  # 售价
    markup_percent = Column(Float, default=20.0)  # 加价百分比
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<MembershipPlan(name={self.name}, price={self.selling_price})>"


class Order(Base):
    """订单表"""
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True)
    order_no = Column(String(50), unique=True, nullable=False)
    user_telegram_id = Column(String(100), nullable=False)
    plan_id = Column(Integer, nullable=False)
    plan_name = Column(String(100))
    cost_price = Column(Float, nullable=False)  # 成本
    selling_price = Column(Float, nullable=False)  # 售价
    profit = Column(Float, nullable=False)  # 利润
    status = Column(String(20), default='pending')  # pending, paid, completed, failed, cancelled
    payment_method = Column(String(50))
    transaction_id = Column(String(100))
    target_username = Column(String(100))  # 需要开通会员的用户名
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    paid_at = Column(DateTime)
    completed_at = Column(DateTime)

    def __repr__(self):
        return f"<Order(order_no={self.order_no}, status={self.status})>"


class PriceHistory(Base):
    """价格历史记录表"""
    __tablename__ = 'price_history'

    id = Column(Integer, primary_key=True)
    plan_id = Column(Integer, nullable=False)
    official_price = Column(Float)
    cost_price = Column(Float)
    selling_price = Column(Float)
    changed_reason = Column(String(200))  # 修改原因
    created_at = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<PriceHistory(plan_id={self.plan_id}, price={self.selling_price})>"


class SystemConfig(Base):
    """系统配置表"""
    __tablename__ = 'system_config'

    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    description = Column(String(200))
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __repr__(self):
        return f"<SystemConfig(key={self.key}, value={self.value})>"


class ActivityLog(Base):
    """操作日志表"""
    __tablename__ = 'activity_logs'

    id = Column(Integer, primary_key=True)
    user_telegram_id = Column(String(100))
    action = Column(String(100))  # 操作类型
    description = Column(Text)  # 操作描述
    ip_address = Column(String(50))
    created_at = Column(DateTime, default=datetime.now)

    def __repr__(self):
        return f"<ActivityLog(action={self.action})>"


# 数据库初始化
def init_db(database_url=None):
    """初始化数据库"""
    if database_url is None:
        database_url = os.getenv('DATABASE_URL', 'sqlite:///bot.db')

    engine = create_engine(database_url, echo=False)
    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    # 初始化默认会员套餐
    if session.query(MembershipPlan).count() == 0:
        default_plans = [
            MembershipPlan(
                name="1个月会员",
                duration_months=1,
                official_price=4.99,
                cost_price=4.50,
                selling_price=5.99,
                markup_percent=20.0
            ),
            MembershipPlan(
                name="6个月会员",
                duration_months=6,
                official_price=24.99,
                cost_price=22.50,
                selling_price=29.99,
                markup_percent=20.0
            ),
            MembershipPlan(
                name="12个月会员",
                duration_months=12,
                official_price=49.99,
                cost_price=45.00,
                selling_price=59.99,
                markup_percent=20.0
            )
        ]
        session.add_all(default_plans)
        session.commit()
        print("✅ 默认会员套餐已创建")

    # 初始化系统配置
    if session.query(SystemConfig).count() == 0:
        default_configs = [
            SystemConfig(key="auto_price_update", value="true", description="是否自动更新价格"),
            SystemConfig(key="default_markup_percent", value="20", description="默认加价百分比"),
            SystemConfig(key="welcome_message", value="欢迎使用 Telegram 会员开通机器人！", description="欢迎消息"),
            SystemConfig(key="payment_instructions", value="请按照以下步骤完成支付...", description="支付说明"),
        ]
        session.add_all(default_configs)
        session.commit()
        print("✅ 系统配置已初始化")

    session.close()
    return engine


def get_session():
    """获取数据库会话"""
    database_url = os.getenv('DATABASE_URL', 'sqlite:///bot.db')
    engine = create_engine(database_url, echo=False)
    Session = sessionmaker(bind=engine)
    return Session()
