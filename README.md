# 金融数据分析系统

基于Python Flask的金融数据分析系统，集成了数据爬取、机器学习预测和AI分析功能。

## 项目概述

本项目是一个综合性的金融数据分析平台，旨在通过数据爬取、机器学习算法和AI大语言模型为用户提供专业的股票分析和投资建议。系统涵盖了从数据获取到分析结果展示的完整流程。

## 功能特性

- **数据爬取**: 从tushare获取股票数据，从财经网站获取相关新闻
- **数据存储**: 将数据存储到MySQL数据库
- **数据可视化**: 提供图表展示股票历史数据
- **机器学习**: 实现分类、回归、聚类三种算法进行股票预测
- **AI集成**: 集成Ollama大语言模型提供专业金融建议
- **用户界面**: 清洁美观的Web界面，支持交互式操作

## 系统架构

```
前端界面 ←→ Flask后端 ←→ 数据库 ←→ 数据处理模块
                ↓
        机器学习模块 ←→ AI集成模块
                ↓
            数据爬取模块
```

## 技术栈

- **后端**: Python Flask
- **数据库**: SQLAlchemy (MySQL)
- **前端**: HTML/CSS/JavaScript, Bootstrap, Plotly.js
- **机器学习**: scikit-learn
- **数据处理**: pandas, numpy
- **AI集成**: Ollama API

## 文件结构

```
金融数据分析系统/
├── app/                    # 应用主模块
│   ├── __init__.py
│   ├── models.py           # 数据库模型
│   ├── database.py         # 数据库连接
│   ├── scraper.py          # 数据爬取模块
│   ├── ml_models.py        # 机器学习模型
│   ├── ai_integration.py   # AI集成模块
│   ├── visualizer.py       # 数据可视化
│   ├── utils.py            # 工具函数
│   └── main.py             # Flask应用主文件
├── static/                 # 静态资源
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── images/
├── templates/              # 前端模板
│   ├── index.html          # 主页面
│   └── base.html           # 基础模板
├── config/                 # 配置文件
│   └── config.py           # 项目配置
├── models/                 # 保存的机器学习模型
├── instance/               # 运行时实例数据
│   └── finance.db          # SQLite数据库文件
├── requirements.txt        # 依赖包列表
├── run.py                  # 运行入口
├── init_db.py              # 数据库初始化脚本
└── README.md               # 项目说明文档
```

## 安装与运行

### 环境要求

- Python 3.8+
- MySQL 5.7+
- Ollama (用于AI功能)

### 安装步骤

1. **克隆或下载项目**
2. **创建虚拟环境**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   # 或
   .venv\Scripts\activate     # Windows
   ```

3. **安装依赖**:
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境**:
   - 在`config/config.py`中设置Tushare API Token
   - 配置Ollama服务URL（默认为 http://localhost:11434）
   - 可选：配置Ollama模型（默认为 qwen:7b）
   - 配置MySQL数据库连接信息（默认为localhost:3306）

5. **初始化数据库**:
   ```bash
   python init_db.py
   ```

6. **运行应用**:
   ```bash
   python run.py
   ```

7. **访问应用**:
   打开浏览器访问 `http://127.0.0.1:8081`

## 环境变量配置

系统支持通过环境变量进行配置，优先级高于配置文件：

- `TUSHARE_TOKEN`: Tushare API Token
- `OLLAMA_URL`: Ollama服务地址（默认: http://localhost:11434）
- `OLLAMA_MODEL`: Ollama模型名称（默认: qwen:7b）
- `MYSQL_HOST`: MySQL主机地址（默认: localhost）
- `MYSQL_PORT`: MySQL端口（默认: 3306）
- `MYSQL_USER`: MySQL用户名（默认: root）
- `MYSQL_PASSWORD`: MySQL密码（默认: as1234567）
- `DATABASE_URL`: 数据库连接URL（优先级最高）

## 使用说明

1. 在首页输入股票代码（如 `000001.SZ` 或 `600000.SH`）
2. 系统将自动获取股票数据、相关新闻并进行处理
3. 在"图表分析"标签页查看K线图等可视化内容
4. 点击"运行机器学习预测"进行AI预测
5. 在"AI分析"和"AI对话"标签页与AI交互获取专业建议

## 模块说明

### 数据爬取模块 (scraper.py)
- `StockScraper`: 从tushare获取股票数据
- `NewsScraper`: 从财经网站获取新闻数据
- `validate_stock_code`: 验证股票代码格式

### 机器学习模块 (ml_models.py)
- `StockPredictor`: 实现三种预测算法
  - 分类算法: 预测涨跌趋势
  - 回归算法: 预测价格区间
  - 聚类算法: 识别相似股票模式
- 特征工程: 计算技术指标和价格特征
- 模型持久化: 将训练好的模型保存到本地

### AI集成模块 (ai_integration.py)
- `OllamaIntegration`: 集成Ollama大模型
- 生成股票分析报告
- 提供风险评估
- 生成投资建议
- 支持与用户对话
- 生成预测见解

### 数据可视化模块 (visualizer.py)
- 生成K线图、折线图、成交量图等
- 提供组合图表展示
- 支持多种图表类型

### 数据处理模块 (utils.py)
- 数据清洗和验证
- 数据库操作封装
- 为机器学习提供数据准备

### 数据库模块 (database.py, models.py)
- 数据库连接管理
- 数据模型定义
- SQLAlchemy ORM模型

## 数据库设计

- `stocks`: 股票基本信息 (股票代码, 名称, 行业, 市场等)
- `stock_data`: 股票历史数据 (开盘价, 收盘价, 最高价, 最低价, 成交量等)
- `news`: 财经新闻数据 (标题, 内容, 链接, 发布日期等)
- `predictions`: 机器学习预测结果 (预测类型, 结果, 置信度等)
- `ai_analysis`: AI分析结果 (分析内容, 分析类型等)

## API接口

### 股票数据接口
- `GET /api/stock/<stock_code>` - 获取股票基本信息
- `POST /api/stock/search` - 搜索股票并获取数据
- `GET /api/stock/<stock_code>/data` - 获取股票历史数据
- `GET /api/stock/<stock_code>/news` - 获取股票相关新闻
- `GET /api/stock/<stock_code>/predictions` - 获取预测结果
- `GET /api/stock/<stock_code>/chart` - 获取图表数据

### AI接口
- `GET /api/stock/<stock_code>/ai_analysis` - 获取AI分析结果
- `POST /api/stock/<stock_code>/ai_analysis/generate` - 生成AI分析
- `POST /api/stock/<stock_code>/predict` - 运行机器学习预测
- `POST /api/chat` - AI对话接口
- `POST /api/reset_chat` - 重置对话历史

## 扩展功能

- 默认使用MySQL数据库
- 可自定义机器学习模型参数
- 支持多轮对话和上下文记忆
- 可扩展更多金融数据源
- 支持多种Ollama模型配置
- 响应式前端设计，支持移动端访问

## 注意事项

- 需要tushare API Token以获取股票数据
- 需要本地运行Ollama服务以使用AI功能
- 首次使用可能需要较长时间来获取和处理数据
- 确保MySQL服务已启动并配置正确的连接信息
- 推荐使用Python 3.8+版本运行项目
- 敏感配置信息（如数据库密码、API密钥）应通过环境变量配置

## 部署建议

1. **生产环境部署**:
   - 使用Gunicorn或uWSGI作为WSGI服务器
   - 配置Nginx作为反向代理
   - 使用Redis作为缓存层（可选）

2. **数据库优化**:
   - 定期清理历史数据
   - 配置数据库连接池
   - 启用查询缓存

3. **安全考虑**:
   - 配置HTTPS
   - 设置API访问限制
   - 定期更新依赖包

## 贡献

欢迎提交Issue和Pull Request来改进此项目。

## 许可证

本项目仅供学习和研究使用。