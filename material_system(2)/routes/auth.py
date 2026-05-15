"""
认证与个人信息路由
设计手册版本：V3.4+
"""
import os, json
from functools import wraps
from flask import Blueprint, request, jsonify, session, send_from_directory
import bcrypt
from database import get_db
from config import Config

auth_bp = Blueprint('auth', __name__, url_prefix='/api')


# ============ 权限装饰器 ============

def require_login(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated


def require_permission(*perm_keys):
    """权限验证装饰器"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': '请先登录'}), 401
            user_perms = session.get('permissions', [])
            if 'admin_config' in user_perms:  # 管理员拥有所有权限
                return f(*args, **kwargs)
            for perm in perm_keys:
                if perm not in user_perms:
                    return jsonify({'error': '权限不足'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def require_admin(f):
    """管理员验证装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        if 'admin_config' not in session.get('permissions', []):
            return jsonify({'error': '权限不足'}), 403
        return f(*args, **kwargs)
    return decorated


def check_permission(perm_key):
    """检查当前用户是否拥有指定权限"""
    if 'admin_config' in session.get('permissions', []):
        return True
    return perm_key in session.get('permissions', [])


# ============ 帮助函数 ============

def load_user_permissions(role_id):
    """加载用户权限列表"""
    db = get_db()
    perms = db.execute(
        "SELECT perm_key FROM role_permissions WHERE role_id=? AND enabled=1",
        (role_id,)
    ).fetchall()
    db.close()
    return [p['perm_key'] for p in perms]


def get_user_role_name(role_id):
    """获取角色名称"""
    db = get_db()
    role = db.execute("SELECT name FROM roles WHERE id=?", (role_id,)).fetchone()
    db.close()
    return role['name'] if role else '未知'


# ============ 登录/登出 API ============

@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({'error': '用户名和密码不能为空'}), 400

    db = get_db()
    user = db.execute(
        "SELECT id, username, password, real_name, role_id, tenant_id FROM users WHERE username=?",
        (username,)
    ).fetchone()
    db.close()

    if not user:
        return jsonify({'error': '用户名或密码错误'}), 401

    # 验证密码 (支持明文旧密码和bcrypt新密码)
    stored_pw = user['password']
    password_valid = False

    # 尝试 bcrypt 验证
    if stored_pw.startswith('$2'):
        try:
            password_valid = bcrypt.checkpw(password.encode('utf-8'), stored_pw.encode('utf-8'))
        except:
            password_valid = False

    # 兼容旧版明文密码
    if not password_valid:
        password_valid = (stored_pw == password)

    if not password_valid:
        return jsonify({'error': '用户名或密码错误'}), 401

    # 获取角色名称和权限
    role_name = get_user_role_name(user['role_id'])
    permissions = load_user_permissions(user['role_id'])

    # 写入 session
    session['user_id'] = user['id']
    session['username'] = user['username']
    session['real_name'] = user['real_name']
    session['role_id'] = user['role_id']
    session['role_name'] = role_name
    session['permissions'] = permissions
    session['tenant_id'] = user['tenant_id']

    return jsonify({
        'success': True,
        'username': user['username'],
        'real_name': user['real_name'],
        'role': role_name,
        'role_id': user['role_id'],
        'permissions': permissions
    })


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """用户登出"""
    session.clear()
    return jsonify({'success': True})


# ============ 当前用户信息 ============

@auth_bp.route('/me', methods=['GET'])
def get_me():
    """获取当前用户信息"""
    if 'user_id' not in session:
        return jsonify({'logged_in': False})

    # 从数据库获取完整用户信息（包含 avatar 和 created_at）
    db = get_db()
    
    # 确保 avatar 字段存在（兼容性检查）
    try:
        user = db.execute(
            "SELECT avatar, created_at FROM users WHERE id=?",
            (session['user_id'],)
        ).fetchone()
    except Exception as e:
        # 如果 avatar 字段不存在，添加它
        if 'no such column: avatar' in str(e):
            try:
                db.execute("ALTER TABLE users ADD COLUMN avatar TEXT DEFAULT NULL")
                db.commit()
                user = db.execute(
                    "SELECT avatar, created_at FROM users WHERE id=?",
                    (session['user_id'],)
                ).fetchone()
            except:
                user = None
        else:
            user = None
    
    avatar_url = None
    created_at = None
    if user:
        if user['avatar']:
            avatar_url = f'/api/uploads/{user["avatar"]}'
        created_at = user['created_at']
    
    db.close()

    return jsonify({
        'logged_in': True,
        'user_id': session.get('user_id'),
        'username': session.get('username'),
        'real_name': session.get('real_name'),
        'role': session.get('role_name'),
        'role_id': session.get('role_id'),
        'permissions': session.get('permissions', []),
        'avatar': avatar_url,
        'created_at': created_at
    })


@auth_bp.route('/me/password', methods=['PUT'])
@require_login
def change_password():
    """修改当前用户密码"""
    data = request.get_json() or {}
    old_password = data.get('old_password', '').strip()
    new_password = data.get('new_password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()

    if not old_password or not new_password:
        return jsonify({'error': '当前密码和新密码不能为空'}), 400

    if len(new_password) < 6:
        return jsonify({'error': '新密码至少6位字符'}), 400

    if new_password != confirm_password:
        return jsonify({'error': '两次输入的新密码不一致'}), 400

    db = get_db()
    user = db.execute(
        "SELECT password FROM users WHERE id=?",
        (session['user_id'],)
    ).fetchone()

    if not user:
        db.close()
        return jsonify({'error': '用户不存在'}), 404

    # 验证旧密码
    stored_pw = user['password']
    old_pw_valid = False

    if stored_pw.startswith('$2'):
        try:
            old_pw_valid = bcrypt.checkpw(old_password.encode('utf-8'), stored_pw.encode('utf-8'))
        except:
            old_pw_valid = False
    else:
        old_pw_valid = (stored_pw == old_password)

    if not old_pw_valid:
        db.close()
        return jsonify({'error': '当前密码错误'}), 401

    # 加密新密码
    hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db.execute("UPDATE users SET password=? WHERE id=?", (hashed, session['user_id']))
    db.commit()
    db.close()

    return jsonify({'success': True})


# ============ 头像上传 ============

@auth_bp.route('/me/avatar', methods=['POST'])
@require_login
def upload_avatar():
    """上传用户头像"""
    # 支持 JSON 格式的 base64 数据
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

            # 头像尺寸 200x200
            img = img.resize((200, 200), Image.LANCZOS)

            filename = f'avatar_{session["user_id"]}.jpg'
            save_path = os.path.join(Config.UPLOAD_DIR, filename)
            img.save(save_path, 'JPEG', quality=85)

            # 保存文件名到数据库
            db = get_db()
            db.execute("UPDATE users SET avatar=? WHERE id=?", (filename, session['user_id']))
            db.commit()
            db.close()

            return jsonify({'success': True, 'avatar_url': f'/api/uploads/{filename}'})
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

            filename = f'avatar_{session["user_id"]}.jpg'
            save_path = os.path.join(Config.UPLOAD_DIR, filename)
            img.save(save_path, 'JPEG', quality=85)

            # 保存文件名到数据库
            db = get_db()
            db.execute("UPDATE users SET avatar=? WHERE id=?", (filename, session['user_id']))
            db.commit()
            db.close()

            return jsonify({'success': True, 'avatar_url': f'/api/uploads/{filename}'})
        except Exception as e:
            return jsonify({'error': f'图片处理失败: {str(e)}'}), 500
    else:
        return jsonify({'error': '未上传文件或图片数据'}), 400


@auth_bp.route('/me/avatar', methods=['DELETE'])
@require_login
def delete_avatar():
    """删除用户头像"""
    filename = f'avatar_{session["user_id"]}.jpg'
    save_path = os.path.join(Config.UPLOAD_DIR, filename)

    if os.path.exists(save_path):
        os.remove(save_path)

    # 清除数据库中的头像记录
    db = get_db()
    db.execute("UPDATE users SET avatar=NULL WHERE id=?", (session['user_id'],))
    db.commit()
    db.close()

    return jsonify({'success': True})


# ============ 权限键清单 API ============

@auth_bp.route('/permissions/keys', methods=['GET'])
@require_admin
def get_permission_keys():
    """获取所有权限键列表"""
    perm_keys = [
        'material_view',    # 查看物料
        'material_add',     # 新增物料
        'material_edit',    # 编辑物料
        'material_delete',  # 删除物料
        'stock_in',         # 入库操作
        'stock_out',        # 领料操作
        'stock_return',     # 还料操作
        'batch_operate',    # 批量操作
        'log_view',         # 查看日志
        'log_export',       # 导出日志
        'user_manage',      # 用户管理
        'role_manage',      # 角色管理
        'admin_config'      # 后台配置
    ]

    perm_names = {
        'material_view': '查看物料',
        'material_add': '新增物料',
        'material_edit': '编辑物料',
        'material_delete': '删除物料',
        'stock_in': '入库操作',
        'stock_out': '领料操作',
        'stock_return': '还料操作',
        'batch_operate': '批量操作',
        'log_view': '查看日志',
        'log_export': '导出日志',
        'user_manage': '用户管理',
        'role_manage': '角色管理',
        'admin_config': '后台配置'
    }

    return jsonify([{'key': k, 'name': perm_names.get(k, k)} for k in perm_keys])


# ============ 文件服务 ============

@auth_bp.route('/uploads/<path:filename>')
def serve_upload(filename):
    """提供上传文件访问"""
    return send_from_directory(Config.UPLOAD_DIR, filename)
