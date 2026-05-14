from flask import Blueprint, request, jsonify, session, redirect, url_for
from database import get_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password)).fetchone()
    db.close()
    if not user:
        return jsonify({'error': '用户名或密码错误'}), 401
    session['user_id'] = user['id']
    session['username'] = user['username']
    session['role'] = user['role']
    return jsonify({'success': True, 'username': username, 'role': user['role']})

@auth_bp.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@auth_bp.route('/api/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'logged_in': False})
    db = get_db()
    user = db.execute("SELECT id, username, real_name, role, created_at FROM users WHERE id=?", (session['user_id'],)).fetchone()
    db.close()
    if user:
        return jsonify({'logged_in': True, 'username': user['username'], 'real_name': user.get('real_name', ''), 'role': user['role'], 'created_at': user['created_at']})
    return jsonify({'logged_in': False})

@auth_bp.route('/api/me/password', methods=['POST'])
def change_password():
    if 'user_id' not in session:
        return jsonify({'error': '未登录'}), 401
    data = request.get_json()
    old_password = data.get('old_password', '').strip()
    new_password = data.get('new_password', '').strip()
    if not old_password or not new_password:
        return jsonify({'error': '当前密码和新密码不能为空'}), 400
    if len(new_password) < 6:
        return jsonify({'error': '新密码至少6位字符'}), 400
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=? AND password=?", (session['user_id'], old_password)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': '当前密码错误'}), 401
    db.execute("UPDATE users SET password=? WHERE id=?", (new_password, session['user_id']))
    db.commit()
    db.close()
    return jsonify({'success': True})

@auth_bp.route('/api/users', methods=['GET'])
def list_users():
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足'}), 403
    db = get_db()
    rows = db.execute("SELECT id, username, real_name, role, created_at FROM users").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@auth_bp.route('/api/users', methods=['POST'])
def create_user():
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    username = data.get('username','').strip()
    password = data.get('password','').strip()
    role = data.get('role', 'operator')
    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400
    db = get_db()
    try:
        db.execute("INSERT INTO users (username, password, role) VALUES (?,?,?)", (username, password, role))
        db.commit()
        db.close()
        return jsonify({'success': True})
    except Exception as e:
        db.close()
        return jsonify({'error': '用户名已存在'}), 400

@auth_bp.route('/api/users/<int:uid>', methods=['DELETE'])
def delete_user(uid):
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足'}), 403
    db = get_db()
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    db.commit()
    db.close()
    return jsonify({'success': True})

# ============ 后台管理 - 管理员二次验证 ============
@auth_bp.route('/api/admin/verify', methods=['POST'])
def admin_verify():
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': '请求格式错误'}), 400
    password = data.get('password', '').strip()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=? AND password=?", 
                      (session['user_id'], password)).fetchone()
    db.close()
    if not user:
        return jsonify({'error': '密码错误，验证失败'}), 401
    session['admin_verified'] = True
    return jsonify({'success': True})

# ============ 后台管理 - Logo上传 ============
import os
from flask import current_app
from werkzeug.utils import secure_filename

@auth_bp.route('/api/admin/logo', methods=['GET'])
def get_logo():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    from config import Config
    logo_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo.png')
    if os.path.exists(logo_path):
        return jsonify({'has_logo': True, 'logo_url': '/uploads/brand_logo.png'})
    return jsonify({'has_logo': False, 'logo_url': ''})

@auth_bp.route('/api/admin/logo', methods=['POST'])
def upload_logo():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'}), 400
    f = request.files['file']
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']:
        return jsonify({'error': '仅支持图片格式（jpg/png/gif/webp/svg）'}), 400
    from config import Config
    save_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo' + ext)
    # 如存在旧logo，删除其他格式
    for old_ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']:
        old_path = os.path.join(Config.UPLOAD_DIR, 'brand_logo' + old_ext)
        if os.path.exists(old_path) and old_ext != ext:
            os.remove(old_path)
    f.save(save_path)
    return jsonify({'success': True, 'logo_url': f'/uploads/brand_logo{ext}'})

# ============ 后台管理 - 数据库字段管理 ============
@auth_bp.route('/api/admin/fields', methods=['GET'])
def get_fields():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    db = get_db()
    cols = db.execute("PRAGMA table_info(materials)").fetchall()
    db.close()
    # 系统内置字段
    system_fields = {'id','uuid','material_code','category','name','spec','stock_qty',
                     'location','level','phone','channel','note1','thumbnail',
                     'barcode_path','qrcode_path','created_at','updated_at','created_by'}
    result = []
    for col in cols:
        result.append({
            'name': col['name'],
            'type': col['type'],
            'is_system': col['name'] in system_fields
        })
    return jsonify(result)

@auth_bp.route('/api/admin/fields', methods=['POST'])
def add_field():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    data = request.get_json()
    field_name = data.get('field_name', '').strip()
    field_type = data.get('field_type', 'TEXT')
    field_default = data.get('field_default', '')

    if not field_name:
        return jsonify({'error': '字段名不能为空'}), 400
    # 只允许字母、数字、下划线
    import re
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', field_name):
        return jsonify({'error': '字段名只能包含字母、数字和下划线，且不能以数字开头'}), 400

    allowed_types = ['TEXT', 'INTEGER', 'REAL']
    if field_type not in allowed_types:
        return jsonify({'error': f'字段类型仅支持: {", ".join(allowed_types)}'}), 400

    db = get_db()
    # 检查是否已存在
    cols = db.execute("PRAGMA table_info(materials)").fetchall()
    existing = [c['name'] for c in cols]
    if field_name in existing:
        db.close()
        return jsonify({'error': f'字段 {field_name} 已存在'}), 400

    default_clause = f" DEFAULT '{field_default}'" if field_default else " DEFAULT ''"
    try:
        db.execute(f"ALTER TABLE materials ADD COLUMN {field_name} {field_type}{default_clause}")
        db.commit()
        db.close()
        return jsonify({'success': True, 'field_name': field_name})
    except Exception as e:
        db.close()
        return jsonify({'error': str(e)}), 500

# ============ 后台管理 - 默认缩略图管理 ============
@auth_bp.route('/api/admin/default-thumbnails', methods=['GET'])
def get_default_thumbnails():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    db = get_db()
    rows = db.execute("SELECT slot, file_path, is_system, updated_at FROM default_thumbnails ORDER BY slot").fetchall()
    db.close()
    result = []
    for r in rows:
        item = dict(r)
        item['is_system'] = bool(r['is_system'])
        if item['file_path']:
            item['url'] = '/uploads/' + item['file_path']
        else:
            item['url'] = ''
        result.append(item)
    return jsonify(result)

@auth_bp.route('/api/admin/default-thumbnails/<int:slot>', methods=['POST'])
def upload_default_thumbnail(slot):
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    if slot not in [1, 2, 3]:
        return jsonify({'error': '无效的槽位'}), 400
    
    from config import Config
    filename = f'default_thumb_{slot}.jpg'
    save_path = os.path.join(Config.UPLOAD_DIR, filename)
    
    # 支持base64数据上传（裁切后的图片）
    image_data = None
    
    # 尝试获取JSON数据
    if request.is_json:
        data = request.get_json(silent=True)
        if data and isinstance(data, dict):
            image_data = data.get('imageData')
    
    # 如果is_json为False或没有获取到数据，强制尝试解析JSON
    if not image_data:
        try:
            data = request.get_json(force=True, silent=True)
            if data and isinstance(data, dict):
                image_data = data.get('imageData')
        except:
            pass
    
    # 如果还是失败，尝试手动解析请求体
    if not image_data:
        try:
            import json
            raw_data = request.get_data(as_text=True)
            if raw_data:
                data = json.loads(raw_data)
                if isinstance(data, dict):
                    image_data = data.get('imageData')
        except:
            pass
    
    if image_data:
        try:
            import base64
            img_data = image_data
            if ',' in img_data:
                img_data = img_data.split(',')[1]
            img_bytes = base64.b64decode(img_data)
            from PIL import Image
            import io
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
        # 处理图片
        try:
            from PIL import Image
            img = Image.open(f)
            if img.mode not in ('RGB', 'RGBA'):
                img = img.convert('RGB')
            img = img.resize((200, 200), Image.LANCZOS)
            img.save(save_path, 'JPEG', quality=85)
        except Exception:
            f.seek(0)
            f.save(save_path)
    else:
        return jsonify({'error': '未上传文件或图片数据'}), 400

    db = get_db()
    db.execute("UPDATE default_thumbnails SET file_path=?, is_system=0, updated_at=datetime('now','localtime') WHERE slot=?",
               (filename, slot))
    db.commit()
    db.close()
    return jsonify({'success': True, 'url': '/uploads/' + filename})

@auth_bp.route('/api/admin/default-thumbnails/reset', methods=['POST'])
def reset_default_thumbnails():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    db = get_db()
    db.execute("UPDATE default_thumbnails SET file_path='', is_system=1, updated_at=datetime('now','localtime') WHERE slot IN (1,2,3)")
    db.commit()
    db.close()
    return jsonify({'success': True})

# ============ 后台管理 - 角色权限管理 ============
@auth_bp.route('/api/admin/permissions', methods=['GET'])
def get_role_permissions():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    db = get_db()
    rows = db.execute("SELECT role, permissions, updated_at FROM role_permissions ORDER BY role").fetchall()
    db.close()
    import json
    result = []
    for r in rows:
        item = dict(r)
        item['permissions'] = json.loads(r['permissions'])
        item['is_preset'] = r['role'] in ['admin', 'warehouse', 'picker', 'guest']
        result.append(item)
    return jsonify(result)

@auth_bp.route('/api/admin/permissions', methods=['POST'])
def save_role_permissions():
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    data = request.get_json()
    role = data.get('role', '').strip()
    permissions = data.get('permissions', {})
    if not role:
        return jsonify({'error': '角色名称不能为空'}), 400

    import json
    db = get_db()
    # 不允许修改预置角色的角色名
    if role in ['admin', 'warehouse', 'picker', 'guest']:
        db.execute("UPDATE role_permissions SET permissions=? WHERE role=?",
                   (json.dumps(permissions), role))
    else:
        db.execute("INSERT OR REPLACE INTO role_permissions (role, permissions, updated_at) VALUES (?, ?, datetime('now','localtime'))",
                   (role, json.dumps(permissions)))
    db.commit()
    db.close()
    return jsonify({'success': True})

@auth_bp.route('/api/admin/permissions/<role>', methods=['DELETE'])
def delete_role_permission(role):
    if session.get('role') != 'admin' or not session.get('admin_verified'):
        return jsonify({'error': '请先完成管理员验证'}), 403
    if role in ['admin', 'warehouse', 'picker', 'guest']:
        return jsonify({'error': '预置角色不可删除'}), 400
    db = get_db()
    db.execute("DELETE FROM role_permissions WHERE role=?", (role,))
    db.commit()
    db.close()
    return jsonify({'success': True})

# ============ 获取当前用户权限 ============
@auth_bp.route('/api/my-permissions', methods=['GET'])
def get_my_permissions():
    if 'role' not in session:
        return jsonify({'error': '未登录'}), 401
    role = session.get('role')
    db = get_db()
    row = db.execute("SELECT permissions FROM role_permissions WHERE role=?", (role,)).fetchone()
    db.close()
    import json
    if row:
        return jsonify({'success': True, 'role': role, 'permissions': json.loads(row['permissions'])})
    # 如果没有配置，返回全部权限
    return jsonify({'success': True, 'role': role, 'permissions': {}})
