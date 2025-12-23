"""
数据库连接配置
"""
from flask_sqlalchemy import SQLAlchemy
from config.config import Config

# 创建全局db实例
db = SQLAlchemy()

def init_db(app):
    """初始化数据库"""
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = Config.SQLALCHEMY_TRACK_MODIFICATIONS
    db.init_app(app)
    return db