"""
用户管理路由
设计手册版本：V3.4+
"""
import json
import bcrypt
from functools import wraps
from flask import Blueprint, request, jsonify, session
from database import get_db

users_bp = Blueprint('users', __name__, url_prefix='/api')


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
        if 'user_manage' not in session.get('permissions', []) and 'admin_config' not in session.get('permissions', []):
            return jsonify({'error': '权限不足'}), 403
        return f(*args, **kwargs)
    return decorated


# ============ 用户列表 ============

@users_bp.route('/users', methods=['GET'])
@require_admin
def list_users():
    """获取用户列表"""
    db = get_db()
    users = db.execute('''
        SELECT u.id, u.username, u.real_name, u.role_id, u.remark, u.created_at, u.updated_at,
               r.name as role_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        ORDER BY u.id
    ''').fetchall()
    db.close()

    return jsonify([dict(u) for u in users])


# ============ 用户详情 ============

@users_bp.route('/users/<int:user_id>', methods=['GET'])
@require_admin
def get_user(user_id):
    """获取用户详情"""
    db = get_db()
    user = db.execute('''
        SELECT u.id, u.username, u.real_name, u.role_id, u.remark, u.created_at, u.updated_at,
               r.name as role_name
        FROM users u
        LEFT JOIN roles r ON u.role_id = r.id
        WHERE u.id=?
    ''', (user_id,)).fetchone()
    db.close()

    if not user:
        return jsonify({'error': '用户不存在'}), 404

    return jsonify(dict(user))


# ============ 新增用户 ============

@users_bp.route('/users', methods=['POST'])
@require_admin
def create_user():
    """新增用户"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    real_name = data.get('real_name', '').strip()
    role_id = data.get('role_id')
    remark = data.get('remark', '').strip()

    # 验证必填项
    if not username:
        return jsonify({'error': '用户名不能为空'}), 400
    if not password:
        return jsonify({'error': '密码不能为空'}), 400
    if len(password) < 6:
        return jsonify({'error': '密码至少6位字符'}), 400
    if password != confirm_password:
        return jsonify({'error': '两次输入的密码不一致'}), 400
    if not real_name:
        return jsonify({'error': '真实姓名不能为空'}), 400
    if not role_id:
        return jsonify({'error': '请选择角色'}), 400

    # 验证角色存在
    db = get_db()
    role = db.execute("SELECT id FROM roles WHERE id=?", (role_id,)).fetchone()
    if not role:
        db.close()
        return jsonify({'error': '选择的角色不存在'}), 400

    # 检查用户名是否已存在
    existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    if existing:
        db.close()
        return jsonify({'error': '用户名已存在'}), 400

    # 加密密码
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    # 插入用户
    cursor = db.execute(
        "INSERT INTO users (username, password, real_name, role_id, remark) VALUES (?, ?, ?, ?, ?)",
        (username, hashed, real_name, role_id, remark)
    )
    user_id = cursor.lastrowid
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(
        session.get('username'),
        'user_create',
        {'user_id': user_id, 'username': username, 'role_id': role_id}
    )

    return jsonify({'success': True, 'user_id': user_id})


# ============ 编辑用户 ============

@users_bp.route('/users/<int:user_id>', methods=['PUT'])
@require_admin
def update_user(user_id):
    """编辑用户信息"""
    db = get_db()

    # 检查用户是否存在
    user = db.execute("SELECT id FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': '用户不存在'}), 404

    data = request.get_json() or {}
    real_name = data.get('real_name', '').strip()
    role_id = data.get('role_id')
    remark = data.get('remark', '').strip()

    # 验证必填项
    if not real_name:
        db.close()
        return jsonify({'error': '真实姓名不能为空'}), 400
    if not role_id:
        db.close()
        return jsonify({'error': '请选择角色'}), 400

    # 验证角色存在
    role = db.execute("SELECT id FROM roles WHERE id=?", (role_id,)).fetchone()
    if not role:
        db.close()
        return jsonify({'error': '选择的角色不存在'}), 400

    # 更新用户
    db.execute(
        "UPDATE users SET real_name=?, role_id=?, remark=?, updated_at=datetime('now','localtime') WHERE id=?",
        (real_name, role_id, remark, user_id)
    )
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(
        session.get('username'),
        'user_update',
        {'user_id': user_id, 'real_name': real_name, 'role_id': role_id}
    )

    return jsonify({'success': True})


# ============ 重置密码 ============

@users_bp.route('/users/<int:user_id>/password', methods=['PUT'])
@require_admin
def reset_user_password(user_id):
    """重置用户密码"""
    db = get_db()

    # 检查用户是否存在
    user = db.execute("SELECT id, username FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': '用户不存在'}), 404

    data = request.get_json() or {}
    new_password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()

    if not new_password:
        db.close()
        return jsonify({'error': '新密码不能为空'}), 400
    if len(new_password) < 6:
        db.close()
        return jsonify({'error': '密码至少6位字符'}), 400
    if new_password != confirm_password:
        db.close()
        return jsonify({'error': '两次输入的密码不一致'}), 400

    # 加密密码
    hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    db.execute("UPDATE users SET password=? WHERE id=?", (hashed, user_id))
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(
        session.get('username'),
        'user_password_reset',
        {'user_id': user_id, 'username': user['username']}
    )

    return jsonify({'success': True})


# ============ 删除用户 ============

@users_bp.route('/users/<int:user_id>', methods=['DELETE'])
@require_admin
def delete_user(user_id):
    """删除用户"""
    # 不允许删除自己
    if user_id == session.get('user_id'):
        return jsonify({'error': '不能删除当前登录账号'}), 400

    db = get_db()

    # 检查用户是否存在
    user = db.execute("SELECT id, username, role_id FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': '用户不存在'}), 404

    # 不允许删除最后一个管理员
    if user['role_id'] == 1:  # 管理员角色
        admin_count = db.execute("SELECT COUNT(*) as cnt FROM users WHERE role_id=1").fetchone()['cnt']
        if admin_count <= 1:
            db.close()
            return jsonify({'error': '不能删除最后一个管理员账号'}), 400

    # 删除用户
    db.execute("DELETE FROM users WHERE id=?", (user_id,))
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(
        session.get('username'),
        'user_delete',
        {'deleted_user_id': user_id, 'username': user['username']}
    )

    return jsonify({'success': True})


# ============ 获取所有角色（下拉框用） ============

@users_bp.route('/users/roles', methods=['GET'])
@require_admin
def get_roles_for_select():
    """获取所有角色列表（用于用户管理下拉框）"""
    db = get_db()
    roles = db.execute("SELECT id, name, is_builtin FROM roles ORDER BY id").fetchall()
    db.close()
    return jsonify([{'id': r['id'], 'name': r['name'], 'is_builtin': bool(r['is_builtin'])} for r in roles])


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
