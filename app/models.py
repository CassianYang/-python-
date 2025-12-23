"""
数据库模型定义
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Stock(db.Model):
    """股票基本信息表"""
    __tablename__ = 'stocks'
    
    stock_code = db.Column(db.String(20), primary_key=True)  # 股票代码
    name = db.Column(db.String(100), nullable=False)          # 股票名称
    industry = db.Column(db.String(100))                      # 所属行业
    market = db.Column(db.String(50))                         # 市场板块
    created_at = db.Column(db.DateTime, default=datetime.now)  # 创建时间
    
    # 关联股票数据
    stock_data = db.relationship('StockData', backref='stock', lazy=True)
    news = db.relationship('News', backref='stock', lazy=True)
    predictions = db.relationship('Prediction', backref='stock', lazy=True)
    ai_analysis = db.relationship('AIAnalysis', backref='stock', lazy=True)

class StockData(db.Model):
    """股票历史数据表"""
    __tablename__ = 'stock_data'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(20), db.ForeignKey('stocks.stock_code'), nullable=False)  # 外键
    trade_date = db.Column(db.Date, nullable=False)           # 交易日期
    open = db.Column(db.Float)                                # 开盘价
    high = db.Column(db.Float)                                # 最高价
    low = db.Column(db.Float)                                 # 最低价
    close = db.Column(db.Float)                               # 收盘价
    volume = db.Column(db.Float)                              # 成交量
    amount = db.Column(db.Float)                              # 成交额
    created_at = db.Column(db.DateTime, default=datetime.now)  # 创建时间

class News(db.Model):
    """财经新闻数据表"""
    __tablename__ = 'news'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(20), db.ForeignKey('stocks.stock_code'), nullable=False)  # 外键
    title = db.Column(db.String(500), nullable=False)         # 新闻标题
    content = db.Column(db.Text)                              # 新闻内容摘要
    url = db.Column(db.String(1000))                          # 新闻链接
    publish_date = db.Column(db.Date)                         # 发布日期
    created_at = db.Column(db.DateTime, default=datetime.now)  # 创建时间

class Prediction(db.Model):
    """机器学习预测结果表"""
    __tablename__ = 'predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(20), db.ForeignKey('stocks.stock_code'), nullable=False)  # 外键
    prediction_type = db.Column(db.String(50), nullable=False)  # 预测类型 (分类/回归/聚类)
    prediction_result = db.Column(db.Text)                    # 预测结果
    confidence = db.Column(db.Float)                          # 置信度
    created_at = db.Column(db.DateTime, default=datetime.now)  # 创建时间

class AIAnalysis(db.Model):
    """大模型分析结果表"""
    __tablename__ = 'ai_analysis'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(20), db.ForeignKey('stocks.stock_code'), nullable=False)  # 外键
    analysis_content = db.Column(db.Text, nullable=False)     # 分析内容
    analysis_type = db.Column(db.String(50))                  # 分析类型 (趋势/建议/风险)
    created_at = db.Column(db.DateTime, default=datetime.now)  # 创建时间