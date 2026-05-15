"""
物料管理系统 Flask 主入口
设计手册版本：V3.4+
"""
from flask import Flask, send_from_directory
from config import Config
from database import init_db
from routes import register_blueprints

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

# 注册所有蓝图
register_blueprints(app)


@app.route('/')
def index():
    """主页"""
    return send_from_directory('templates', 'index.html')


@app.route('/<path:filename>')
def static_files(filename):
    """静态文件服务"""
    return send_from_directory('static', filename)


if __name__ == '__main__':
    init_db()
    print("\n" + "=" * 50)
    print("  物料管理系统 V3.5")
    print("  设计版本: V3.4+")
    print("=" * 50)
    print("  请在浏览器打开: http://localhost:5000")
    print("  默认账号: admin / admin123")
    print("=" * 50 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=False)
