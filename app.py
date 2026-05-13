from flask import Flask, send_from_directory
from config import Config
from database import init_db
from routes.materials import materials_bp
from routes.stock import stock_bp
from routes.auth import auth_bp

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY

app.register_blueprint(materials_bp)
app.register_blueprint(stock_bp)
app.register_blueprint(auth_bp)

@app.route('/')
def index():
    return send_from_directory('templates', 'index.html')

if __name__ == '__main__':
    init_db()
    print("\n========================================")
    print("  物料管理系统已启动")
    print("  请在浏览器打开: http://localhost:5000")
    print("  默认账号: admin / admin123")
    print("========================================\n")
    app.run(host='0.0.0.0', port=5000, debug=False)
