"""
角色管理路由
设计手册版本：V3.4+
"""
from functools import wraps
from flask import Blueprint, request, jsonify, session
from database import get_db

roles_bp = Blueprint('roles', __name__, url_prefix='/api')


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


# ============ 角色列表 ============

@roles_bp.route('/roles', methods=['GET'])
@require_admin
def list_roles():
    """获取所有角色列表"""
    db = get_db()
    roles = db.execute(
        "SELECT id, name, is_builtin, created_at, updated_at FROM roles ORDER BY id"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in roles])


# ============ 角色详情 ============

@roles_bp.route('/roles/<int:role_id>', methods=['GET'])
@require_admin
def get_role(role_id):
    """获取角色详情"""
    db = get_db()
    role = db.execute(
        "SELECT id, name, is_builtin, created_at, updated_at FROM roles WHERE id=?",
        (role_id,)
    ).fetchone()
    db.close()

    if not role:
        return jsonify({'error': '角色不存在'}), 404

    return jsonify(dict(role))


# ============ 新增角色 ============

@roles_bp.route('/roles', methods=['POST'])
@require_admin
def create_role():
    """新增自定义角色"""
    data = request.get_json() or {}
    name = data.get('name', '').strip()

    if not name:
        return jsonify({'error': '角色名称不能为空'}), 400

    # 检查是否已存在
    db = get_db()
    existing = db.execute("SELECT id FROM roles WHERE name=?", (name,)).fetchone()
    if existing:
        db.close()
        return jsonify({'error': '角色名称已存在'}), 400

    cursor = db.execute(
        "INSERT INTO roles (name, is_builtin) VALUES (?, 0)",
        (name,)
    )
    role_id = cursor.lastrowid

    # 如果有预设权限，一并写入
    permissions = data.get('permissions', {})
    for perm_key, enabled in permissions.items():
        db.execute(
            "INSERT INTO role_permissions (role_id, perm_key, enabled) VALUES (?, ?, ?)",
            (role_id, perm_key, 1 if enabled else 0)
        )

    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(session.get('username'), 'role_create', {'role_id': role_id, 'name': name})

    return jsonify({'success': True, 'role_id': role_id})


# ============ 更新角色 ============

@roles_bp.route('/roles/<int:role_id>', methods=['PUT'])
@require_admin
def update_role(role_id):
    """更新角色信息（仅名称）"""
    db = get_db()
    role = db.execute("SELECT is_builtin FROM roles WHERE id=?", (role_id,)).fetchone()

    if not role:
        db.close()
        return jsonify({'error': '角色不存在'}), 404

    # 内置角色不允许修改名称
    if role['is_builtin']:
        db.close()
        return jsonify({'error': '内置角色名称不可修改'}), 400

    data = request.get_json() or {}
    name = data.get('name', '').strip()

    if not name:
        db.close()
        return jsonify({'error': '角色名称不能为空'}), 400

    db.execute("UPDATE roles SET name=? WHERE id=?", (name, role_id))
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(session.get('username'), 'role_update', {'role_id': role_id, 'name': name})

    return jsonify({'success': True})


# ============ 删除角色 ============

@roles_bp.route('/roles/<int:role_id>', methods=['DELETE'])
@require_admin
def delete_role(role_id):
    """删除自定义角色"""
    db = get_db()
    role = db.execute("SELECT is_builtin FROM roles WHERE id=?", (role_id,)).fetchone()

    if not role:
        db.close()
        return jsonify({'error': '角色不存在'}), 404

    if role['is_builtin']:
        db.close()
        return jsonify({'error': '内置角色不可删除'}), 400

    # 检查是否有用户绑定
    user_count = db.execute("SELECT COUNT(*) as cnt FROM users WHERE role_id=?", (role_id,)).fetchone()['cnt']
    if user_count > 0:
        db.close()
        return jsonify({'error': f'该角色下有 {user_count} 个用户，无法删除'}), 400

    # 删除角色权限
    db.execute("DELETE FROM role_permissions WHERE role_id=?", (role_id,))
    # 删除角色
    db.execute("DELETE FROM roles WHERE id=? AND is_builtin=0", (role_id,))
    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(session.get('username'), 'role_delete', {'role_id': role_id})

    return jsonify({'success': True})


# ============ 角色权限配置 ============

@roles_bp.route('/roles/<int:role_id>/permissions', methods=['GET'])
@require_admin
def get_role_permissions(role_id):
    """获取角色权限配置"""
    db = get_db()

    # 获取角色信息
    role = db.execute("SELECT id, name, is_builtin FROM roles WHERE id=?", (role_id,)).fetchone()
    if not role:
        db.close()
        return jsonify({'error': '角色不存在'}), 404

    # 获取该角色的所有权限
    perms = db.execute(
        "SELECT perm_key, enabled FROM role_permissions WHERE role_id=?",
        (role_id,)
    ).fetchall()

    permissions = {}
    for p in perms:
        permissions[p['perm_key']] = bool(p['enabled'])

    db.close()

    return jsonify({
        'role_id': role['id'],
        'name': role['name'],
        'is_builtin': bool(role['is_builtin']),
        'permissions': permissions
    })


@roles_bp.route('/roles/<int:role_id>/permissions', methods=['PUT'])
@require_admin
def update_role_permissions(role_id):
    """更新角色权限配置"""
    db = get_db()

    # 获取角色信息
    role = db.execute("SELECT id, name FROM roles WHERE id=?", (role_id,)).fetchone()
    if not role:
        db.close()
        return jsonify({'error': '角色不存在'}), 404

    data = request.get_json() or {}
    permissions = data.get('permissions', {})

    # 清除旧权限
    db.execute("DELETE FROM role_permissions WHERE role_id=?", (role_id,))

    # 写入新权限
    for perm_key, enabled in permissions.items():
        db.execute(
            "INSERT INTO role_permissions (role_id, perm_key, enabled) VALUES (?, ?, ?)",
            (role_id, perm_key, 1 if enabled else 0)
        )

    db.commit()
    db.close()

    # 记录操作日志
    _log_operation(
        session.get('username'),
        'role_permission_update',
        {'role_id': role_id, 'role_name': role['name'], 'permissions': permissions}
    )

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


import json
