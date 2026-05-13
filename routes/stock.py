from flask import Blueprint, request, jsonify, session
from database import get_db

stock_bp = Blueprint('stock', __name__)

def require_login(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated

def check_role(*roles):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') not in roles:
                return jsonify({'error': '权限不足'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

@stock_bp.route('/api/stock/in', methods=['POST'])
@require_login
def stock_in():
    role = session.get('role')
    if role not in ['admin', 'warehouse']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    mid = data.get('material_id')
    qty = int(data.get('quantity', 0))
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404
    before = row['stock_qty']
    after = before + qty
    db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
    db.execute('''INSERT INTO operation_logs
        (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
        VALUES ('入库',?,?,?,?,?,?,?,?)''',
        (mid, row['name'], row['material_code'], qty, session.get('username',''), data.get('remark',''), before, after))
    db.commit()
    db.close()
    return jsonify({'success': True, 'stock_after': after})

@stock_bp.route('/api/stock/batch-in', methods=['POST'])
@require_login
def stock_batch_in():
    role = session.get('role')
    if role not in ['admin', 'warehouse']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    items = data.get('items', [])  # [{id, qty, remark}]
    qty = int(data.get('quantity', 0))
    remark = data.get('remark', '')
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    results = []
    for item in items:
        mid = item.get('id')
        row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
        if not row:
            continue
        before = row['stock_qty']
        after = before + qty
        db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
        db.execute('''INSERT INTO operation_logs
            (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
            VALUES ('入库',?,?,?,?,?,?,?,?)''',
            (mid, row['name'], row['material_code'], qty, session.get('username',''), item.get('remark', remark), before, after))
        results.append({'id': mid, 'success': True, 'stock_after': after})
    db.commit()
    db.close()
    return jsonify({'success': True, 'count': len(results), 'results': results})

@stock_bp.route('/api/stock/out', methods=['POST'])
@require_login
def stock_out():
    data = request.get_json()
    mid = data.get('material_id')
    qty = int(data.get('quantity', 0))
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404
    before = row['stock_qty']
    if before < qty:
        db.close()
        return jsonify({'error': f'库存不足，当前库存：{before}'}), 400
    after = before - qty
    db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
    db.execute('''INSERT INTO operation_logs
        (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
        VALUES ('领料',?,?,?,?,?,?,?,?)''',
        (mid, row['name'], row['material_code'], qty, session.get('username',''), data.get('remark',''), before, after))
    db.commit()
    db.close()
    return jsonify({'success': True, 'stock_after': after})

@stock_bp.route('/api/stock/batch-out', methods=['POST'])
@require_login
def stock_batch_out():
    role = session.get('role')
    if role not in ['admin', 'warehouse', 'picker']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    items = data.get('items', [])
    qty = int(data.get('quantity', 0))
    remark = data.get('remark', '')
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    results = []
    errors = []
    for item in items:
        mid = item.get('id')
        row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
        if not row:
            errors.append({'id': mid, 'error': '物料不存在'})
            continue
        before = row['stock_qty']
        if before < qty:
            errors.append({'id': mid, 'error': f'库存不足({before})'})
            continue
        after = before - qty
        db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
        db.execute('''INSERT INTO operation_logs
            (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
            VALUES ('领料',?,?,?,?,?,?,?,?)''',
            (mid, row['name'], row['material_code'], qty, session.get('username',''), item.get('remark', remark), before, after))
        results.append({'id': mid, 'success': True, 'stock_after': after})
    db.commit()
    db.close()
    return jsonify({'success': True, 'count': len(results), 'results': results, 'errors': errors})

@stock_bp.route('/api/stock/return', methods=['POST'])
@require_login
def stock_return():
    role = session.get('role')
    if role not in ['admin', 'warehouse', 'picker']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    mid = data.get('material_id')
    qty = int(data.get('quantity', 0))
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404
    before = row['stock_qty']
    after = before + qty
    db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
    db.execute('''INSERT INTO operation_logs
        (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
        VALUES ('还料',?,?,?,?,?,?,?,?)''',
        (mid, row['name'], row['material_code'], qty, session.get('username',''), data.get('remark',''), before, after))
    db.commit()
    db.close()
    return jsonify({'success': True, 'stock_after': after})

@stock_bp.route('/api/stock/batch-return', methods=['POST'])
@require_login
def stock_batch_return():
    role = session.get('role')
    if role not in ['admin', 'warehouse', 'picker']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    items = data.get('items', [])
    qty = int(data.get('quantity', 0))
    remark = data.get('remark', '')
    if qty <= 0:
        return jsonify({'error': '数量必须大于0'}), 400
    db = get_db()
    results = []
    for item in items:
        mid = item.get('id')
        row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
        if not row:
            continue
        before = row['stock_qty']
        after = before + qty
        db.execute("UPDATE materials SET stock_qty=?, updated_at=datetime('now','localtime') WHERE id=?", (after, mid))
        db.execute('''INSERT INTO operation_logs
            (operation_type, material_id, material_name, material_code, quantity, operator, remark, stock_before, stock_after)
            VALUES ('还料',?,?,?,?,?,?,?,?)''',
            (mid, row['name'], row['material_code'], qty, session.get('username',''), item.get('remark', remark), before, after))
        results.append({'id': mid, 'success': True, 'stock_after': after})
    db.commit()
    db.close()
    return jsonify({'success': True, 'count': len(results), 'results': results})

@stock_bp.route('/api/logs', methods=['GET'])
@require_login
def get_logs():
    db = get_db()
    q = request.args
    sql = "SELECT * FROM operation_logs WHERE 1=1"
    params = []
    if q.get('operation_type'):
        sql += " AND operation_type=?"
        params.append(q['operation_type'])
    if q.get('material_name'):
        sql += " AND material_name LIKE ?"
        params.append(f"%{q['material_name']}%")
    if q.get('operator'):
        sql += " AND operator=?"
        params.append(q['operator'])
    if q.get('date_from'):
        sql += " AND operated_at >= ?"
        params.append(q['date_from'])
    if q.get('date_to'):
        sql += " AND operated_at <= ?"
        params.append(q['date_to'] + ' 23:59:59')
    sql += " ORDER BY id DESC LIMIT 500"
    rows = db.execute(sql, params).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@stock_bp.route('/api/stats', methods=['GET'])
@require_login
def get_stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) as c FROM materials").fetchone()['c']
    low_stock = db.execute("SELECT COUNT(*) as c FROM materials WHERE stock_qty <= 5").fetchone()['c']
    recent_logs = db.execute("SELECT * FROM operation_logs ORDER BY id DESC LIMIT 5").fetchall()
    db.close()
    return jsonify({
        'total_materials': total,
        'low_stock_count': low_stock,
        'recent_logs': [dict(r) for r in recent_logs]
    })
