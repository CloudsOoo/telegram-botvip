import os
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv
from models import get_session, User, MembershipPlan, Order, ActivityLog
import uuid

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# 配置
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
ADMIN_USER_IDS = [int(uid) for uid in os.getenv('ADMIN_USER_IDS', '').split(',') if uid]


def is_admin(user_id: int) -> bool:
    """检查用户是否为管理员"""
    return user_id in ADMIN_USER_IDS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """启动命令"""
    user = update.effective_user
    session = get_session()

    try:
        # 记录用户信息
        db_user = session.query(User).filter_by(telegram_id=str(user.id)).first()
        if not db_user:
            db_user = User(
                telegram_id=str(user.id),
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name
            )
            session.add(db_user)
            session.commit()
            logger.info(f"新用户注册: {user.username} ({user.id})")

        # 记录活动
        log = ActivityLog(
            user_telegram_id=str(user.id),
            action="start",
            description="启动机器人"
        )
        session.add(log)
        session.commit()

        welcome_text = (
            f"👋 你好 {user.first_name}!\n\n"
            "🎉 欢迎使用 Telegram Premium 会员开通机器人！\n\n"
            "📱 功能介绍：\n"
            "• 快速开通 Telegram Premium 会员\n"
            "• 支持 1/6/12 个月套餐\n"
            "• 价格透明，即买即用\n\n"
            "🛒 请选择操作："
        )

        keyboard = [
            [InlineKeyboardButton("📦 查看套餐", callback_data="view_plans")],
            [InlineKeyboardButton("📋 我的订单", callback_data="my_orders")],
            [InlineKeyboardButton("❓ 帮助说明", callback_data="help")]
        ]

        if is_admin(user.id):
            keyboard.append([InlineKeyboardButton("⚙️ 管理面板", callback_data="admin_panel")])

        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(welcome_text, reply_markup=reply_markup)

    finally:
        session.close()


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理按钮回调"""
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "view_plans":
        await show_plans(update, context)
    elif data == "my_orders":
        await show_my_orders(update, context)
    elif data == "help":
        await show_help(update, context)
    elif data == "admin_panel":
        await show_admin_panel(update, context)
    elif data.startswith("buy_"):
        await process_buy(update, context)
    elif data.startswith("confirm_order_"):
        await confirm_order(update, context)
    elif data == "back_to_main":
        await back_to_main(update, context)


async def show_plans(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示会员套餐"""
    query = update.callback_query
    session = get_session()

    try:
        plans = session.query(MembershipPlan).filter_by(is_active=True).all()

        text = "📦 Telegram Premium 会员套餐\n\n"

        keyboard = []
        for plan in plans:
            profit_margin = ((plan.selling_price - plan.cost_price) / plan.cost_price * 100)
            text += (
                f"💎 {plan.name}\n"
                f"   💰 售价: ${plan.selling_price:.2f}\n"
                f"   📊 官方价: ${plan.official_price:.2f}\n"
                f"   📈 利润率: {profit_margin:.1f}%\n\n"
            )
            keyboard.append([
                InlineKeyboardButton(
                    f"购买 {plan.name} - ${plan.selling_price:.2f}",
                    callback_data=f"buy_{plan.id}"
                )
            ])

        keyboard.append([InlineKeyboardButton("🔙 返回主菜单", callback_data="back_to_main")])
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(text, reply_markup=reply_markup)

    finally:
        session.close()


async def process_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理购买请求"""
    query = update.callback_query
    user = update.effective_user
    session = get_session()

    try:
        plan_id = int(query.data.split('_')[1])
        plan = session.query(MembershipPlan).filter_by(id=plan_id).first()

        if not plan:
            await query.edit_message_text("❌ 套餐不存在")
            return

        # 保存购买信息到 context
        context.user_data['buying_plan_id'] = plan_id

        text = (
            f"📦 购买 {plan.name}\n\n"
            f"💰 价格: ${plan.selling_price:.2f}\n"
            f"⏰ 时长: {plan.duration_months} 个月\n\n"
            f"📝 请输入需要开通会员的 Telegram 用户名\n"
            f"（例如: @username 或 username）"
        )

        keyboard = [[InlineKeyboardButton("🔙 返回套餐列表", callback_data="view_plans")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(text, reply_markup=reply_markup)

    finally:
        session.close()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理文本消息"""
    user = update.effective_user
    message_text = update.message.text

    # 检查是否正在购买流程中
    if 'buying_plan_id' in context.user_data:
        await handle_username_input(update, context, message_text)
    else:
        await update.message.reply_text(
            "请使用 /start 命令开始使用机器人",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 开始", callback_data="back_to_main")]
            ])
        )


async def handle_username_input(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str):
    """处理用户名输入"""
    user = update.effective_user
    session = get_session()

    try:
        plan_id = context.user_data.get('buying_plan_id')
        plan = session.query(MembershipPlan).filter_by(id=plan_id).first()

        if not plan:
            await update.message.reply_text("❌ 套餐信息错误，请重新开始")
            context.user_data.clear()
            return

        # 清理用户名
        username = username.strip().replace('@', '')

        # 创建订单
        order_no = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"
        profit = plan.selling_price - plan.cost_price

        order = Order(
            order_no=order_no,
            user_telegram_id=str(user.id),
            plan_id=plan.id,
            plan_name=plan.name,
            cost_price=plan.cost_price,
            selling_price=plan.selling_price,
            profit=profit,
            status='pending',
            target_username=username
        )
        session.add(order)
        session.commit()

        # 记录活动
        log = ActivityLog(
            user_telegram_id=str(user.id),
            action="create_order",
            description=f"创建订单: {order_no}"
        )
        session.add(log)
        session.commit()

        text = (
            f"✅ 订单已创建\n\n"
            f"📋 订单号: {order_no}\n"
            f"📦 套餐: {plan.name}\n"
            f"👤 用户名: @{username}\n"
            f"💰 金额: ${plan.selling_price:.2f}\n\n"
            f"💳 支付方式：\n"
            f"请联系管理员完成支付\n\n"
            f"支付完成后，管理员将为您开通会员"
        )

        keyboard = [
            [InlineKeyboardButton("✅ 我已支付", callback_data=f"confirm_order_{order.id}")],
            [InlineKeyboardButton("🔙 返回主菜单", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(text, reply_markup=reply_markup)

        # 通知管理员
        await notify_admin_new_order(context, order, plan, username)

        # 清理购买流程数据
        context.user_data.pop('buying_plan_id', None)

    finally:
        session.close()


async def notify_admin_new_order(context: ContextTypes.DEFAULT_TYPE, order, plan, username):
    """通知管理员新订单"""
    admin_text = (
        f"🔔 新订单通知\n\n"
        f"📋 订单号: {order.order_no}\n"
        f"👤 用户ID: {order.user_telegram_id}\n"
        f"📦 套餐: {plan.name}\n"
        f"👤 目标用户: @{username}\n"
        f"💰 售价: ${plan.selling_price:.2f}\n"
        f"💵 成本: ${plan.cost_price:.2f}\n"
        f"📈 利润: ${order.profit:.2f}\n"
        f"⏰ 时间: {order.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
    )

    for admin_id in ADMIN_USER_IDS:
        try:
            await context.bot.send_message(chat_id=admin_id, text=admin_text)
        except Exception as e:
            logger.error(f"通知管理员失败: {e}")


async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """确认订单支付"""
    query = update.callback_query
    await query.answer("订单已提交，等待管理员确认")


async def show_my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示我的订单"""
    query = update.callback_query
    user = update.effective_user
    session = get_session()

    try:
        orders = session.query(Order).filter_by(
            user_telegram_id=str(user.id)
        ).order_by(Order.created_at.desc()).limit(10).all()

        if not orders:
            text = "📋 您还没有订单"
        else:
            text = "📋 我的订单\n\n"
            status_emoji = {
                'pending': '⏳',
                'paid': '💳',
                'completed': '✅',
                'failed': '❌',
                'cancelled': '🚫'
            }
            for order in orders:
                emoji = status_emoji.get(order.status, '❓')
                text += (
                    f"{emoji} {order.order_no}\n"
                    f"   {order.plan_name} - ${order.selling_price:.2f}\n"
                    f"   状态: {order.status}\n"
                    f"   时间: {order.created_at.strftime('%Y-%m-%d %H:%M')}\n\n"
                )

        keyboard = [[InlineKeyboardButton("🔙 返回主菜单", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(text, reply_markup=reply_markup)

    finally:
        session.close()


async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示帮助信息"""
    query = update.callback_query

    text = (
        "❓ 帮助说明\n\n"
        "🔹 如何购买会员？\n"
        "1. 点击「查看套餐」选择合适的套餐\n"
        "2. 输入需要开通的 Telegram 用户名\n"
        "3. 完成支付\n"
        "4. 等待管理员开通\n\n"
        "🔹 支付方式\n"
        "请联系管理员获取支付信息\n\n"
        "🔹 开通时间\n"
        "支付后 1-24 小时内开通\n\n"
        "🔹 联系客服\n"
        "如有问题请联系管理员"
    )

    keyboard = [[InlineKeyboardButton("🔙 返回主菜单", callback_data="back_to_main")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(text, reply_markup=reply_markup)


async def show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示管理面板"""
    query = update.callback_query
    user = update.effective_user

    if not is_admin(user.id):
        await query.answer("⛔️ 您没有管理员权限")
        return

    text = (
        "⚙️ 管理面板\n\n"
        "请访问 Web 后台进行详细管理\n"
        f"地址: http://your-server:5000/admin\n\n"
        "功能：\n"
        "• 订单管理\n"
        "• 价格设置\n"
        "• 数据统计\n"
        "• 收益分析"
    )

    keyboard = [[InlineKeyboardButton("🔙 返回主菜单", callback_data="back_to_main")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(text, reply_markup=reply_markup)


async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """返回主菜单"""
    query = update.callback_query
    user = update.effective_user

    welcome_text = (
        f"👋 你好 {user.first_name}!\n\n"
        "🎉 欢迎使用 Telegram Premium 会员开通机器人！\n\n"
        "🛒 请选择操作："
    )

    keyboard = [
        [InlineKeyboardButton("📦 查看套餐", callback_data="view_plans")],
        [InlineKeyboardButton("📋 我的订单", callback_data="my_orders")],
        [InlineKeyboardButton("❓ 帮助说明", callback_data="help")]
    ]

    if is_admin(user.id):
        keyboard.append([InlineKeyboardButton("⚙️ 管理面板", callback_data="admin_panel")])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(welcome_text, reply_markup=reply_markup)


def main():
    """启动机器人"""
    if not BOT_TOKEN:
        logger.error("❌ 请在 .env 文件中设置 TELEGRAM_BOT_TOKEN")
        return

    # 创建应用
    application = Application.builder().token(BOT_TOKEN).build()

    # 注册处理器
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # 启动机器人
    logger.info("🤖 机器人启动中...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    from models import init_db
    init_db()
    main()
