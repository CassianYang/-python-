"""
应用运行入口
"""
from app.main import create_app

app = create_app()

if __name__ == '__main__':
    print("启动金融数据分析系统...")
    print("访问 http://127.0.0.1:8081 查看应用")
    app.run(debug=True, host='127.0.0.1', port=8081)