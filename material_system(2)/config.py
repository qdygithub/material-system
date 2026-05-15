"""
物料管理系统配置文件
设计手册版本：V3.4+
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'material-system-secret-2026-v34'
    DATABASE = os.path.join(DATA_DIR, 'material.db')
    UPLOAD_FOLDER = UPLOAD_DIR
    UPLOAD_DIR = UPLOAD_DIR
    MAX_CONTENT_LENGTH = 40 * 1024 * 1024  # 40MB (附件最大)
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'pdf', 'doc', 'docx', 'xls', 'xlsx'}

    # 默认管理员初始密码
    ADMIN_INIT_PW = os.environ.get('ADMIN_INIT_PW', 'admin123')

    # 租户配置 (单机版固定)
    DEFAULT_TENANT = 'default_tenant'
