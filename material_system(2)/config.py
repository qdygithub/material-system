import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

class Config:
    SECRET_KEY = 'material-system-secret-2026'
    DATABASE = os.path.join(DATA_DIR, 'material.db')
    UPLOAD_FOLDER = UPLOAD_DIR
    UPLOAD_DIR = UPLOAD_DIR   # 方便route直接用
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
