"""
Flask 后台管理系统
提供 API 接口和管理界面
"""
import os
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from sqlalchemy import func, and_
from dotenv import load_dotenv
from models import (
    init_db, get_session,
    User, MembershipPlan, Order, PriceHistory, SystemConfig, ActivityLog
)
from price_updater import price_updater

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'your-secret-key-change-this')
CORS(app)

# 管理员认证配置
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')


def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='用户名或密码错误')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """登出"""
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
@login_required
def dashboard():
    """管理后台首页"""
    return render_template('dashboard.html')


# ==================== API 接口 ====================

@app.route('/api/stats/overview')
@login_required
def api_stats_overview():
    """获取概览统计数据"""
    db_session = get_session()
    try:
        # 总订单数
        total_orders = db_session.query(Order).count()

        # 待处理订单
        pending_orders = db_session.query(Order).filter_by(status='pending').count()

        # 已完成订单
        completed_orders = db_session.query(Order).filter_by(status='completed').count()

        # 总收入
        total_revenue = db_session.query(func.sum(Order.selling_price)).filter(
            Order.status.in_(['completed', 'paid'])
        ).scalar() or 0

        # 总成本
        total_cost = db_session.query(func.sum(Order.cost_price)).filter(
            Order.status.in_(['completed', 'paid'])
        ).scalar() or 0

        # 总利润
        total_profit = db_session.query(func.sum(Order.profit)).filter(
            Order.status.in_(['completed', 'paid'])
        ).scalar() or 0

        # 今日订单数
        today = datetime.now().date()
        today_orders = db_session.query(Order).filter(
            func.date(Order.created_at) == today
        ).count()

        # 今日收入
        today_revenue = db_session.query(func.sum(Order.selling_price)).filter(
            and_(
                func.date(Order.created_at) == today,
                Order.status.in_(['completed', 'paid'])
            )
        ).scalar() or 0

        # 用户总数
        total_users = db_session.query(User).count()

        # 活跃套餐数
        active_plans = db_session.query(MembershipPlan).filter_by(is_active=True).count()

        return jsonify({
            'success': True,
            'data': {
                'total_orders': total_orders,
                'pending_orders': pending_orders,
                'completed_orders': completed_orders,
                'total_revenue': round(total_revenue, 2),
                'total_cost': round(total_cost, 2),
                'total_profit': round(total_profit, 2),
                'profit_margin': round((total_profit / total_revenue * 100) if total_revenue > 0 else 0, 2),
                'today_orders': today_orders,
                'today_revenue': round(today_revenue, 2),
                'total_users': total_users,
                'active_plans': active_plans
            }
        })

    finally:
        db_session.close()


@app.route('/api/stats/revenue_trend')
@login_required
def api_stats_revenue_trend():
    """获取收入趋势数据（最近30天）"""
    db_session = get_session()
    try:
        days = int(request.args.get('days', 30))
        start_date = datetime.now().date() - timedelta(days=days)

        # 按日期分组统计
        daily_stats = db_session.query(
            func.date(Order.created_at).label('date'),
            func.count(Order.id).label('order_count'),
            func.sum(Order.selling_price).label('revenue'),
            func.sum(Order.cost_price).label('cost'),
            func.sum(Order.profit).label('profit')
        ).filter(
            and_(
                func.date(Order.created_at) >= start_date,
                Order.status.in_(['completed', 'paid'])
            )
        ).group_by(
            func.date(Order.created_at)
        ).order_by(
            func.date(Order.created_at)
        ).all()

        result = []
        for stat in daily_stats:
            result.append({
                'date': stat.date.strftime('%Y-%m-%d'),
                'order_count': stat.order_count,
                'revenue': round(stat.revenue or 0, 2),
                'cost': round(stat.cost or 0, 2),
                'profit': round(stat.profit or 0, 2)
            })

        return jsonify({
            'success': True,
            'data': result
        })

    finally:
        db_session.close()


@app.route('/api/plans')
@login_required
def api_get_plans():
    """获取所有套餐"""
    db_session = get_session()
    try:
        plans = db_session.query(MembershipPlan).all()
        result = []

        for plan in plans:
            result.append({
                'id': plan.id,
                'name': plan.name,
                'duration_months': plan.duration_months,
                'official_price': round(plan.official_price, 2),
                'cost_price': round(plan.cost_price, 2),
                'selling_price': round(plan.selling_price, 2),
                'markup_percent': round(plan.markup_percent, 2),
                'profit_per_order': round(plan.selling_price - plan.cost_price, 2),
                'is_active': plan.is_active,
                'updated_at': plan.updated_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return jsonify({
            'success': True,
            'data': result
        })

    finally:
        db_session.close()


@app.route('/api/plans/<int:plan_id>', methods=['PUT'])
@login_required
def api_update_plan(plan_id):
    """更新套餐价格"""
    db_session = get_session()
    try:
        plan = db_session.query(MembershipPlan).filter_by(id=plan_id).first()
        if not plan:
            return jsonify({'success': False, 'message': '套餐不存在'}), 404

        data = request.json

        # 更新价格
        if 'official_price' in data:
            plan.official_price = float(data['official_price'])

        if 'cost_price' in data:
            plan.cost_price = float(data['cost_price'])

        if 'selling_price' in data:
            plan.selling_price = float(data['selling_price'])

        if 'markup_percent' in data:
            plan.markup_percent = float(data['markup_percent'])

        if 'is_active' in data:
            plan.is_active = bool(data['is_active'])

        plan.updated_at = datetime.now()

        # 记录价格历史
        history = PriceHistory(
            plan_id=plan.id,
            official_price=plan.official_price,
            cost_price=plan.cost_price,
            selling_price=plan.selling_price,
            changed_reason='后台手动修改'
        )
        db_session.add(history)

        db_session.commit()

        return jsonify({
            'success': True,
            'message': '套餐更新成功'
        })

    except Exception as e:
        db_session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500
    finally:
        db_session.close()


@app.route('/api/orders')
@login_required
def api_get_orders():
    """获取订单列表"""
    db_session = get_session()
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')

        query = db_session.query(Order)

        if status:
            query = query.filter_by(status=status)

        # 总数
        total = query.count()

        # 分页
        orders = query.order_by(Order.created_at.desc()).offset(
            (page - 1) * per_page
        ).limit(per_page).all()

        result = []
        for order in orders:
            result.append({
                'id': order.id,
                'order_no': order.order_no,
                'user_telegram_id': order.user_telegram_id,
                'plan_name': order.plan_name,
                'cost_price': round(order.cost_price, 2),
                'selling_price': round(order.selling_price, 2),
                'profit': round(order.profit, 2),
                'status': order.status,
                'target_username': order.target_username,
                'created_at': order.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'notes': order.notes
            })

        return jsonify({
            'success': True,
            'data': {
                'orders': result,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        })

    finally:
        db_session.close()


@app.route('/api/orders/<int:order_id>/status', methods=['PUT'])
@login_required
def api_update_order_status(order_id):
    """更新订单状态"""
    db_session = get_session()
    try:
        order = db_session.query(Order).filter_by(id=order_id).first()
        if not order:
            return jsonify({'success': False, 'message': '订单不存在'}), 404

        data = request.json
        new_status = data.get('status')

        if new_status not in ['pending', 'paid', 'completed', 'failed', 'cancelled']:
            return jsonify({'success': False, 'message': '无效的状态'}), 400

        order.status = new_status

        if new_status == 'paid' and not order.paid_at:
            order.paid_at = datetime.now()

        if new_status == 'completed' and not order.completed_at:
            order.completed_at = datetime.now()

        if 'notes' in data:
            order.notes = data['notes']

        db_session.commit()

        return jsonify({
            'success': True,
            'message': '订单状态已更新'
        })

    except Exception as e:
        db_session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500
    finally:
        db_session.close()


@app.route('/api/price/update', methods=['POST'])
@login_required
def api_trigger_price_update():
    """手动触发价格更新"""
    try:
        price_updater.update_prices()
        return jsonify({
            'success': True,
            'message': '价格更新已触发'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500


@app.route('/api/config')
@login_required
def api_get_config():
    """获取系统配置"""
    db_session = get_session()
    try:
        configs = db_session.query(SystemConfig).all()
        result = {}

        for config in configs:
            result[config.key] = {
                'value': config.value,
                'description': config.description
            }

        return jsonify({
            'success': True,
            'data': result
        })

    finally:
        db_session.close()


@app.route('/api/config/<key>', methods=['PUT'])
@login_required
def api_update_config(key):
    """更新系统配置"""
    db_session = get_session()
    try:
        config = db_session.query(SystemConfig).filter_by(key=key).first()
        if not config:
            return jsonify({'success': False, 'message': '配置项不存在'}), 404

        data = request.json
        config.value = data.get('value', config.value)
        config.updated_at = datetime.now()

        db_session.commit()

        return jsonify({
            'success': True,
            'message': '配置已更新'
        })

    except Exception as e:
        db_session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        }), 500
    finally:
        db_session.close()


def main():
    """启动 Flask 应用"""
    # 初始化数据库
    init_db()

    # 启动价格更新器
    from price_updater import start_price_updater
    start_price_updater()

    # 启动 Flask
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'

    print(f"\n{'='*50}")
    print(f"🚀 后台管理系统启动成功！")
    print(f"{'='*50}")
    print(f"📍 访问地址: http://{host}:{port}")
    print(f"👤 用户名: {ADMIN_USERNAME}")
    print(f"🔑 密码: {ADMIN_PASSWORD}")
    print(f"{'='*50}\n")

    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    main()
