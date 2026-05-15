"""
Flask 蓝图注册
设计手册版本：V3.4+
"""
from flask import Flask
from routes.auth import auth_bp
from routes.materials import materials_bp
from routes.stock import stock_bp
from routes.admin import admin_bp
from routes.roles import roles_bp
from routes.users import users_bp


def register_blueprints(app: Flask):
    """注册所有蓝图"""
    app.register_blueprint(auth_bp)
    app.register_blueprint(materials_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(roles_bp)
    app.register_blueprint(users_bp)
