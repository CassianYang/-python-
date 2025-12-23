"""
数据库初始化脚本
用于创建项目所需的数据库表结构
"""
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models import db
from config.config import Config
from flask import Flask


def init_database():
    """初始化数据库表"""
    print("开始初始化数据库...")
    
    # 创建Flask应用实例
    app = Flask(__name__)
    
    # 使用配置中的数据库URI
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # 初始化数据库
    db.init_app(app)
    
    try:
        # 创建所有表
        with app.app_context():
            print(f"正在连接数据库: {Config.SQLALCHEMY_DATABASE_URI}")
            db.create_all()
            print("✅ 数据库表创建成功!")
            
            # 验证表是否创建成功
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            print(f"已创建的表: {tables}")
            
            # 检查关键表是否存在
            required_tables = ['stocks', 'stock_data', 'news', 'predictions', 'ai_analysis']
            missing_tables = [table for table in required_tables if table not in tables]
            
            if missing_tables:
                print(f"❌ 缺少表: {missing_tables}")
                return False
            else:
                print("✅ 所有必需的表都已成功创建")
                return True
                
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_database_connection():
    """检查数据库连接"""
    print("\n--- 检查数据库连接 ---")
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    
    try:
        with app.app_context():
            # 尝试执行一个简单的查询
            result = db.session.execute(db.text("SELECT 1"))
            print("✅ 数据库连接正常")
            return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False


if __name__ == "__main__":
    print("项目数据库初始化")
    print("=" * 50)
    
    # 检查数据库连接
    if not check_database_connection():
        print("\n💥 数据库连接失败，请检查配置!")
        sys.exit(1)
    
    # 初始化数据库
    success = init_database()
    
    if success:
        print("\n🎉 数据库初始化完成!")
        print("所有必需的表结构已创建成功")
    else:
        print("\n💥 数据库初始化失败!")
        sys.exit(1)
