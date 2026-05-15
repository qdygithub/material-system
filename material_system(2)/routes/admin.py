"""
后台管理路由
设计手册版本：V3.4+
包含：Logo管理、系统配置、扩展字段、默认缩略图
"""
import os, json, re
import bcrypt
from functools import wraps
from flask import Blueprint, request, jsonify, session, send_from_directory
from database import get_db
from config import Config

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


def require_login(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        if 'admin_config' not in session.get('permissions', []):
            return jsonify({'error': '权限不足'}), 403
        return f(*args, **kwargs)
    return decorated


# ============ 管理员二次验证 ============

@admin_bp.route('/verify', methods=['POST'])
@require_login
def admin_verify():
    """管理员二次验证（敏感操作前验证密码）"""
    data = request.get_json() or {}
    password = data.get('password', '').strip()

    if not password:
        return jsonify({'error': '密码不能为空'}), 400

    db = get_db()
    user = db.execute(
        "SELECT password FROM users WHERE id=?",
        (session['user_id'],)
    ).fetchone()
    db.close()

    if not user:
        return jsonify({'error': '用户不存在'}), 404

    # 验证密码
    stored_pw = user['password']
    password_valid = False

    if stored_pw.startswith('$2'):
        try:
            password_valid = bcrypt.checkpw(password.encode('utf-8'), stored_pw.encode('utf-8'))
        except:
            password_valid = False
    else:
        password_valid = (stored_pw == password)

    if not password_valid:
        return jsonify({'error': '密码错误，验证失败'}), 401

    session['admin_verified'] = True
    return jsonify({'success': True})


def check_admin_verified():
    """检查管理员是否已验证"""
    return session.get('admin_verified', False)


# ============ Logo 管理 ============

@admin_bp.route('/logo', methods=['GET'])
@require_admin
def get_logo():
    """获取当前Logo"""
    logo_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo.png')
    if os.path.exists(logo_path):
        return jsonify({'has_logo': True, 'logo_url': '/api/uploads/brand_logo.png'})
    return jsonify({'has_logo': False, 'logo_url': ''})


@admin_bp.route('/logo', methods=['POST'])
@require_admin
def upload_logo():
    """上传Logo"""
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'}), 400

    f = request.files['file']
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']:
        return jsonify({'error': '仅支持图片格式（jpg/png/gif/webp/svg）'}), 400

    # 删除旧logo
    for old_ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']:
        old_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo' + old_ext)
        if os.path.exists(old_path):
            os.remove(old_path)

    # 保存新logo
    save_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo' + ext)
    f.save(save_path)

    # 记录操作日志
    _log_operation(session.get('username'), 'logo_upload', {'file': f.filename})

    return jsonify({'success': True, 'logo_url': f'/api/uploads/brand_logo{ext}'})


@admin_bp.route('/logo', methods=['DELETE'])
@require_admin
def delete_logo():
    """删除Logo"""
    for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']:
        path = os.path.join(Config.UPLOAD_DIR, 'brand_logo' + ext)
        if os.path.exists(path):
            os.remove(path)

    _log_operation(session.get('username'), 'logo_delete', {})
    return jsonify({'success': True})


# ============ 系统配置管理 ============

@admin_bp.route('/config', methods=['GET'])
@require_admin
def get_config():
    """获取系统配置"""
    db = get_db()
    configs = db.execute("SELECT cfg_key, cfg_value FROM system_config").fetchall()
    db.close()

    result = {c['cfg_key']: c['cfg_value'] for c in configs}
    return jsonify(result)


@admin_bp.route('/config', methods=['POST'])
@require_admin
def save_config():
    """保存系统配置"""
    data = request.get_json() or {}

    db = get_db()
    for key, value in data.items():
        db.execute(
            "INSERT OR REPLACE INTO system_config (cfg_key, cfg_value, updated_at) VALUES (?, ?, datetime('now','localtime'))",
            (key, str(value))
        )
    db.commit()
    db.close()

    _log_operation(session.get('username'), 'config_update', data)
    return jsonify({'success': True})


# ============ 扩展字段管理 ============

@admin_bp.route('/fields', methods=['GET'])
@require_admin
def get_fields():
    """获取物料扩展字段列表"""
    db = get_db()
    cols = db.execute("PRAGMA table_info(materials)").fetchall()
    db.close()

    # 系统内置字段（不可删除）
    system_fields = {
        'id', 'tenant_id', 'uuid_code', 'code_mode', 'material_code',
        'category', 'sub_category', 'item_name', 'name', 'spec',
        'stock', 'unit', 'unit_price', 'freight', 'location',
        'phone', 'channel', 'purchase_link', 'thumb', 'thumb_history',
        'barcode_path', 'qrcode_path', 'remark1', 'remark2_ref',
        'extra_fields', 'created_at', 'created_by', 'updated_at', 'updated_by'
    }

    result = []
    for col in cols:
        result.append({
            'name': col['name'],
            'type': col['type'],
            'is_system': col['name'] in system_fields
        })
    return jsonify(result)


@admin_bp.route('/fields', methods=['POST'])
@require_admin
def add_field():
    """添加扩展字段"""
    data = request.get_json() or {}
    field_name = data.get('field_name', '').strip()
    field_type = data.get('field_type', 'TEXT')
    field_default = data.get('field_default', '')

    if not field_name:
        return jsonify({'error': '字段名不能为空'}), 400

    # 字段名验证：只能字母、数字、下划线
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', field_name):
        return jsonify({'error': '字段名只能包含字母、数字和下划线，且不能以数字开头'}), 400

    # 限制字段类型
    allowed_types = ['TEXT', 'INTEGER', 'REAL', 'NUMERIC(10,2)']
    if field_type not in allowed_types:
        return jsonify({'error': f'字段类型仅支持: {", ".join(allowed_types)}'}), 400

    db = get_db()

    # 检查是否已存在
    cols = db.execute("PRAGMA table_info(materials)").fetchall()
    existing = [c['name'] for c in cols]
    if field_name in existing:
        db.close()
        return jsonify({'error': f'字段 {field_name} 已存在'}), 400

    # 添加字段
    default_clause = f" DEFAULT '{field_default}'" if field_default else ""
    try:
        db.execute(f"ALTER TABLE materials ADD COLUMN {field_name} {field_type}{default_clause}")
        db.commit()
        db.close()

        _log_operation(session.get('username'), 'field_add', {'field_name': field_name, 'type': field_type})
        return jsonify({'success': True, 'field_name': field_name})
    except Exception as e:
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 默认缩略图管理 ============

@admin_bp.route('/default-thumb', methods=['GET'])
@require_admin
def get_default_thumbnails():
    """获取默认缩略图列表"""
    db = get_db()
    rows = db.execute(
        "SELECT slot, file_path, is_system, updated_at FROM default_thumbnails ORDER BY slot"
    ).fetchall()
    db.close()

    result = []
    for r in rows:
        item = dict(r)
        item['is_system'] = bool(r['is_system'])
        if item['file_path']:
            item['url'] = f'/api/uploads/{item["file_path"]}'
        else:
            item['url'] = ''
        result.append(item)
    return jsonify(result)


@admin_bp.route('/default-thumbnails/<int:slot>', methods=['POST'])
@require_admin
def upload_default_thumbnail(slot):
    """上传默认缩略图"""
    if slot not in [1, 2, 3]:
        return jsonify({'error': '无效的槽位'}), 400

    filename = f'default_thumb_{slot}.jpg'
    save_path = os.path.join(Config.UPLOAD_DIR, filename)

    # 处理图片上传（支持 base64 和文件上传）
    image_data = None
    if request.is_json:
        data = request.get_json(silent=True)
        if data and isinstance(data, dict):
            image_data = data.get('imageData')

    if image_data:
        try:
            import base64
            from PIL import Image
            import io

            img_data = image_data
            if ',' in img_data:
                img_data = img_data.split(',')[1]
            img_bytes = base64.b64decode(img_data)
            img = Image.open(io.BytesIO(img_bytes))
            if img.mode not in ('RGB', 'RGBA'):
                img = img.convert('RGB')
            img = img.resize((200, 200), Image.LANCZOS)
            img.save(save_path, 'JPEG', quality=85)
        except Exception as e:
            return jsonify({'error': f'图片处理失败: {str(e)}'}), 500
    elif 'file' in request.files:
        f = request.files['file']
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            return jsonify({'error': '仅支持图片格式（jpg/png/gif/webp）'}), 400
        try:
            from PIL import Image
            img = Image.open(f)
            if img.mode not in ('RGB', 'RGBA'):
                img = img.convert('RGB')
            img = img.resize((200, 200), Image.LANCZOS)
            img.save(save_path, 'JPEG', quality=85)
        except:
            f.seek(0)
            f.save(save_path)
    else:
        return jsonify({'error': '未上传文件或图片数据'}), 400

    db = get_db()
    db.execute(
        "UPDATE default_thumbnails SET file_path=?, is_system=0, updated_at=datetime('now','localtime') WHERE slot=?",
        (filename, slot)
    )
    db.commit()
    db.close()

    return jsonify({'success': True, 'url': f'/api/uploads/{filename}'})


@admin_bp.route('/default-thumb/reset', methods=['POST'])
@require_admin
def reset_default_thumbnails():
    """重置所有默认缩略图"""
    db = get_db()
    db.execute(
        "UPDATE default_thumbnails SET file_path='', is_system=1, updated_at=datetime('now','localtime') WHERE slot IN (1,2,3)"
    )
    db.commit()
    db.close()

    # 删除文件
    for slot in [1, 2, 3]:
        path = os.path.join(Config.UPLOAD_DIR, f'default_thumb_{slot}.jpg')
        if os.path.exists(path):
            os.remove(path)

    _log_operation(session.get('username'), 'thumbnails_reset', {})
    return jsonify({'success': True})


# ============ 模板管理 ============

@admin_bp.route('/templates/<field_type>', methods=['GET'])
@require_admin
def get_templates(field_type):
    """获取指定类型的全部模板"""
    db = get_db()
    rows = db.execute(
        "SELECT id, type, value, use_count, created_at FROM templates WHERE type=? ORDER BY use_count DESC",
        (field_type,)
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@admin_bp.route('/templates/<field_type>', methods=['DELETE'])
@require_admin
def delete_template(field_type):
    """删除模板项"""
    data = request.get_json() or {}
    value = data.get('value', '').strip()

    if not value:
        return jsonify({'error': '模板值不能为空'}), 400

    db = get_db()
    db.execute("DELETE FROM templates WHERE type=? AND value=?", (field_type, value))
    db.commit()
    db.close()

    return jsonify({'success': True})


# ============ 辅助函数 ============

def _log_operation(operator, action, detail):
    """记录操作日志"""
    try:
        db = get_db()
        db.execute(
            "INSERT INTO operation_logs (operator, action, detail) VALUES (?, ?, ?)",
            (operator, action, json.dumps(detail, ensure_ascii=False))
        )
        db.commit()
        db.close()
    except:
        pass
