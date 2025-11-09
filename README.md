# 🤖 Telegram Premium 会员自动开通机器人

一个功能完整的 Telegram Premium 会员自动开通系统，包含机器人、后台管理、价格自动调整和利润可视化功能。

## ✨ 核心功能

### 1. Telegram 机器人
- ✅ 自动处理会员开通请求
- ✅ 多套餐选择（1/6/12个月）
- ✅ 订单管理和状态跟踪
- ✅ 用户友好的交互界面
- ✅ 管理员通知系统

### 2. 后台管理系统
- 📊 数据可视化仪表板
- 💰 收入、成本、利润实时统计
- 📈 30天趋势图表
- 📋 订单管理
- 💎 套餐价格管理
- ⚙️ 系统配置

### 3. 自动调价系统
- 🔄 定时检查官方价格
- 🤖 自动调整售价
- 📝 价格变更历史记录
- ⚡ 手动触发更新
- 📊 自定义加价百分比

### 4. 数据分析
- 💵 实时收入统计
- 📊 成本利润分析
- 📈 趋势可视化图表
- 🎯 利润率计算
- 📅 按日期统计

## 🚀 快速开始

### 环境要求

- Python 3.8+
- SQLite (默认) 或 PostgreSQL
- 稳定的网络连接

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd telegram-botvip
```

2. **配置环境变量**
```bash
cp .env.example .env
nano .env  # 编辑配置文件
```

必需配置：
```env
# Telegram Bot Token (从 @BotFather 获取)
TELEGRAM_BOT_TOKEN=your_bot_token_here

# 管理员 Telegram ID (逗号分隔)
ADMIN_USER_IDS=123456789,987654321

# 后台管理员账户
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_password

# 其他配置使用默认值即可
```

3. **运行启动脚本**
```bash
chmod +x start.sh
./start.sh
```

或者手动启动：

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python3 -c "from models import init_db; init_db()"

# 启动机器人（终端1）
python3 bot.py

# 启动后台管理（终端2）
python3 app.py
```

4. **访问后台管理**

打开浏览器访问: `http://localhost:5000`

默认账户:
- 用户名: `admin`
- 密码: `admin123` (请在 .env 中修改)

## 📖 使用指南

### 获取 Telegram Bot Token

1. 在 Telegram 中搜索 `@BotFather`
2. 发送 `/newbot` 创建新机器人
3. 按提示设置机器人名称和用户名
4. 复制获得的 Token 到 `.env` 文件

### 获取用户 ID

1. 在 Telegram 中搜索 `@userinfobot`
2. 点击 Start 获取你的用户 ID
3. 将 ID 添加到 `.env` 的 `ADMIN_USER_IDS`

### 机器人使用

用户在 Telegram 中：

1. 搜索你的机器人并启动 `/start`
2. 点击「查看套餐」浏览可用套餐
3. 选择需要的套餐
4. 输入需要开通会员的 Telegram 用户名
5. 按提示完成支付
6. 等待管理员处理

管理员操作：

1. 收到新订单通知
2. 确认支付后在后台将订单状态改为「已完成」
3. 为用户开通会员

### 后台管理

#### 仪表板
- 查看总收入、利润、订单数据
- 查看收入趋势图表
- 实时监控待处理订单

#### 套餐管理
- 查看所有套餐及价格
- 手动修改售价
- 启用/禁用套餐
- 触发价格更新

#### 订单管理
- 查看所有订单
- 按状态筛选订单
- 更新订单状态
- 添加备注

## 🔧 配置说明

### 价格配置

在 `.env` 文件中设置官方价格：

```env
# Telegram Premium 官方价格 (USD)
OFFICIAL_PRICE_1MONTH=4.99
OFFICIAL_PRICE_6MONTH=24.99
OFFICIAL_PRICE_12MONTH=49.99

# 默认加价百分比
DEFAULT_MARKUP_PERCENT=20

# 自动更新价格
AUTO_PRICE_UPDATE=true

# 价格检查间隔（秒）
PRICE_CHECK_INTERVAL=3600
```

### 自动调价

系统会：
1. 每小时检查官方价格（可配置）
2. 检测到价格变化时自动调整
3. 根据加价百分比计算新售价
4. 记录价格变更历史

也可以在后台手动触发价格更新。

### 数据库

默认使用 SQLite，无需额外配置。

如需使用 PostgreSQL：

```env
DATABASE_URL=postgresql://user:password@localhost/dbname
```

## 📊 数据库结构

系统包含以下数据表：

- `users` - 用户信息
- `membership_plans` - 会员套餐
- `orders` - 订单记录
- `price_history` - 价格历史
- `system_config` - 系统配置
- `activity_logs` - 操作日志

## 🔐 安全建议

1. **修改默认密码**
   - 在 `.env` 中设置强密码

2. **保护 Bot Token**
   - 不要公开分享 Token
   - 定期更换 Token

3. **限制管理员**
   - 只添加可信用户到 `ADMIN_USER_IDS`

4. **使用 HTTPS**
   - 生产环境建议使用 Nginx + SSL

5. **备份数据**
   - 定期备份 `bot.db` 数据库文件

## 🚀 部署

### 使用 systemd (Linux)

1. 创建服务文件 `/etc/systemd/system/telegram-bot.service`:

```ini
[Unit]
Description=Telegram Premium Bot
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/telegram-botvip
Environment=PATH=/path/to/telegram-botvip/venv/bin
ExecStart=/path/to/telegram-botvip/venv/bin/python3 bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

2. 启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
```

### 使用 Docker

```bash
# 构建镜像（如果有 Dockerfile）
docker build -t telegram-bot .

# 运行容器
docker run -d --name telegram-bot \
  --env-file .env \
  -p 5000:5000 \
  telegram-bot
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 📈 性能优化

1. **数据库优化**
   - 生产环境使用 PostgreSQL
   - 定期清理过期数据

2. **缓存**
   - 添加 Redis 缓存常用数据
   - 减少数据库查询

3. **异步处理**
   - 使用消息队列处理订单
   - 后台任务异步执行

## 🐛 常见问题

### 机器人无响应

1. 检查 Token 是否正确
2. 确认网络连接正常
3. 查看日志 `logs/bot.log`

### 后台无法访问

1. 检查端口 5000 是否被占用
2. 确认防火墙设置
3. 查看 Flask 日志

### 价格未自动更新

1. 检查 `AUTO_PRICE_UPDATE=true`
2. 确认定时任务正常运行
3. 手动触发更新测试

## 📝 开发路线图

- [ ] 支付网关集成 (Stripe, PayPal)
- [ ] 多语言支持
- [ ] 更多统计图表
- [ ] 优惠券系统
- [ ] 用户推荐奖励
- [ ] API 接口文档
- [ ] 移动端后台界面

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

如有问题，请通过以下方式联系：

- GitHub Issues
- Email: your-email@example.com

## ⚠️ 免责声明

本项目仅供学习和研究使用。使用本系统进行商业活动时，请确保遵守当地法律法规和 Telegram 的服务条款。

---

**祝您使用愉快！** 🎉
