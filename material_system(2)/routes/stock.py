"""
库存管理路由
设计手册版本：V3.4+
核心原则：所有库存变动必须通过 transactions 流水，禁止直接修改 materials.stock
"""
import json, csv, io
from functools import wraps
from decimal import Decimal
from flask import Blueprint, request, jsonify, session, make_response
from database import get_db

stock_bp = Blueprint('stock', __name__, url_prefix='/api')


def require_login(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated


def require_permission(*perms):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': '请先登录'}), 401
            user_perms = session.get('permissions', [])
            if 'admin_config' in user_perms:
                return f(*args, **kwargs)
            for perm in perms:
                if perm not in user_perms:
                    return jsonify({'error': '权限不足'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


# ============ 入库操作 ============

@stock_bp.route('/stock/in', methods=['POST'])
@require_permission('stock_in')
def stock_in():
    """入库操作"""
    data = request.get_json() or {}
    material_id = data.get('material_id')
    quantity = data.get('quantity')
    remark = data.get('remark', '').strip()
    thumb = data.get('thumb')  # 可选：入库时拍照

    # 验证
    if not material_id:
        return jsonify({'error': '物料ID不能为空'}), 400
    if not quantity or float(quantity) <= 0:
        return jsonify({'error': '入库数量必须大于0'}), 400

    quantity = Decimal(str(quantity))

    db = get_db()

    # 获取物料当前库存
    material = db.execute(
        "SELECT id, name, stock, uuid_code FROM materials WHERE id=?",
        (material_id,)
    ).fetchone()

    if not material:
        db.close()
        return jsonify({'error': '物料不存在'}), 404

    before_stock = Decimal(str(material['stock'] or 0))
    after_stock = before_stock + quantity

    # 开启事务：写入流水 + 更新库存
    try:
        # 1. 写入库存流水
        db.execute('''
            INSERT INTO transactions (
                material_id, material_uuid, trans_type, quantity,
                before_stock, after_stock, operator, remark, thumb
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            material_id,
            material['uuid_code'],
            'in',
            quantity,
            before_stock,
            after_stock,
            session.get('username'),
            remark,
            thumb
        ))

        # 2. 更新物料库存（仅通过流水驱动）
        db.execute(
            "UPDATE materials SET stock=? WHERE id=?",
            (after_stock, material_id)
        )

        # 3. 记录操作日志
        db.execute('''
            INSERT INTO operation_logs (operator, action, material_id, material_uuid, detail)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            session.get('username'),
            'stock_in',
            material_id,
            material['uuid_code'],
            json.dumps({
                'material_name': material['name'],
                'quantity': float(quantity),
                'before': float(before_stock),
                'after': float(after_stock),
                'remark': remark
            }, ensure_ascii=False)
        ))

        db.commit()
        db.close()

        return jsonify({
            'success': True,
            'before_stock': float(before_stock),
            'after_stock': float(after_stock),
            'quantity': float(quantity)
        })

    except Exception as e:
        db.rollback()
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 领料操作 ============

@stock_bp.route('/stock/out', methods=['POST'])
@require_permission('stock_out')
def stock_out():
    """领料操作"""
    data = request.get_json() or {}
    material_id = data.get('material_id')
    quantity = data.get('quantity')
    remark = data.get('remark', '').strip()

    # 验证
    if not material_id:
        return jsonify({'error': '物料ID不能为空'}), 400
    if not quantity or float(quantity) <= 0:
        return jsonify({'error': '领料数量必须大于0'}), 400

    quantity = Decimal(str(quantity))

    db = get_db()

    # 获取物料当前库存
    material = db.execute(
        "SELECT id, name, stock, uuid_code FROM materials WHERE id=?",
        (material_id,)
    ).fetchone()

    if not material:
        db.close()
        return jsonify({'error': '物料不存在'}), 404

    before_stock = Decimal(str(material['stock'] or 0))
    after_stock = before_stock - quantity

    # 检查库存是否充足
    if after_stock < 0:
        db.close()
        return jsonify({
            'error': '库存不足',
            'available': float(before_stock),
            'requested': float(quantity)
        }), 400

    # 开启事务
    try:
        # 1. 写入库存流水
        db.execute('''
            INSERT INTO transactions (
                material_id, material_uuid, trans_type, quantity,
                before_stock, after_stock, operator, remark
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            material_id,
            material['uuid_code'],
            'out',
            quantity,
            before_stock,
            after_stock,
            session.get('username'),
            remark
        ))

        # 2. 更新物料库存
        db.execute(
            "UPDATE materials SET stock=? WHERE id=?",
            (after_stock, material_id)
        )

        # 3. 记录操作日志
        db.execute('''
            INSERT INTO operation_logs (operator, action, material_id, material_uuid, detail)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            session.get('username'),
            'stock_out',
            material_id,
            material['uuid_code'],
            json.dumps({
                'material_name': material['name'],
                'quantity': float(quantity),
                'before': float(before_stock),
                'after': float(after_stock),
                'remark': remark
            }, ensure_ascii=False)
        ))

        db.commit()
        db.close()

        return jsonify({
            'success': True,
            'before_stock': float(before_stock),
            'after_stock': float(after_stock),
            'quantity': float(quantity)
        })

    except Exception as e:
        db.rollback()
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 还料操作 ============

@stock_bp.route('/stock/return', methods=['POST'])
@require_permission('stock_return')
def stock_return():
    """还料操作（视为特殊入库）"""
    data = request.get_json() or {}
    material_id = data.get('material_id')
    quantity = data.get('quantity')
    remark = data.get('remark', '').strip()

    # 验证
    if not material_id:
        return jsonify({'error': '物料ID不能为空'}), 400
    if not quantity or float(quantity) <= 0:
        return jsonify({'error': '还料数量必须大于0'}), 400

    quantity = Decimal(str(quantity))

    db = get_db()

    material = db.execute(
        "SELECT id, name, stock, uuid_code FROM materials WHERE id=?",
        (material_id,)
    ).fetchone()

    if not material:
        db.close()
        return jsonify({'error': '物料不存在'}), 404

    before_stock = Decimal(str(material['stock'] or 0))
    after_stock = before_stock + quantity

    try:
        # 1. 写入库存流水
        db.execute('''
            INSERT INTO transactions (
                material_id, material_uuid, trans_type, quantity,
                before_stock, after_stock, operator, remark
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            material_id,
            material['uuid_code'],
            'return',
            quantity,
            before_stock,
            after_stock,
            session.get('username'),
            remark
        ))

        # 2. 更新物料库存
        db.execute(
            "UPDATE materials SET stock=? WHERE id=?",
            (after_stock, material_id)
        )

        # 3. 记录操作日志
        db.execute('''
            INSERT INTO operation_logs (operator, action, material_id, material_uuid, detail)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            session.get('username'),
            'stock_return',
            material_id,
            material['uuid_code'],
            json.dumps({
                'material_name': material['name'],
                'quantity': float(quantity),
                'before': float(before_stock),
                'after': float(after_stock),
                'remark': remark
            }, ensure_ascii=False)
        ))

        db.commit()
        db.close()

        return jsonify({
            'success': True,
            'before_stock': float(before_stock),
            'after_stock': float(after_stock),
            'quantity': float(quantity)
        })

    except Exception as e:
        db.rollback()
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 批量入库 ============

@stock_bp.route('/stock/batch-in', methods=['POST'])
@require_permission('stock_in', 'batch_operate')
def batch_stock_in():
    """批量入库"""
    data = request.get_json() or {}
    items = data.get('items', [])
    remark = data.get('remark', '').strip()

    if not items:
        return jsonify({'error': '请提供入库明细'}), 400

    db = get_db()
    success_count = 0
    errors = []

    try:
        for item in items:
            material_id = item.get('material_id')
            quantity = item.get('quantity')

            if not material_id or not quantity or float(quantity) <= 0:
                errors.append(f"物料ID {material_id} 参数错误")
                continue

            quantity = Decimal(str(quantity))

            material = db.execute(
                "SELECT id, name, stock, uuid_code FROM materials WHERE id=?",
                (material_id,)
            ).fetchone()

            if not material:
                errors.append(f"物料ID {material_id} 不存在")
                continue

            before_stock = Decimal(str(material['stock'] or 0))
            after_stock = before_stock + quantity

            db.execute('''
                INSERT INTO transactions (
                    material_id, material_uuid, trans_type, quantity,
                    before_stock, after_stock, operator, remark
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                material_id,
                material['uuid_code'],
                'in',
                quantity,
                before_stock,
                after_stock,
                session.get('username'),
                remark
            ))

            db.execute(
                "UPDATE materials SET stock=? WHERE id=?",
                (after_stock, material_id)
            )

            success_count += 1

        db.commit()
        db.close()

        return jsonify({
            'success': True,
            'count': success_count,
            'errors': errors if errors else None
        })

    except Exception as e:
        db.rollback()
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 批量领料 ============

@stock_bp.route('/stock/batch-out', methods=['POST'])
@require_permission('stock_out', 'batch_operate')
def batch_stock_out():
    """批量领料"""
    data = request.get_json() or {}
    items = data.get('items', [])
    remark = data.get('remark', '').strip()

    if not items:
        return jsonify({'error': '请提供领料明细'}), 400

    db = get_db()

    # 预检查库存
    for item in items:
        material_id = item.get('material_id')
        quantity = item.get('quantity', 0)

        material = db.execute(
            "SELECT id, name, stock FROM materials WHERE id=?",
            (material_id,)
        ).fetchone()

        if not material:
            db.close()
            return jsonify({'error': f'物料ID {material_id} 不存在'}), 400

        if float(material['stock'] or 0) < float(quantity):
            db.close()
            return jsonify({
                'error': '库存不足',
                'material_id': material_id,
                'material_name': material['name'],
                'available': float(material['stock'] or 0),
                'requested': float(quantity)
            }), 400

    # 执行批量领料
    success_count = 0
    try:
        for item in items:
            material_id = item.get('material_id')
            quantity = Decimal(str(item.get('quantity', 0)))

            material = db.execute(
                "SELECT id, name, stock, uuid_code FROM materials WHERE id=?",
                (material_id,)
            ).fetchone()

            before_stock = Decimal(str(material['stock'] or 0))
            after_stock = before_stock - quantity

            db.execute('''
                INSERT INTO transactions (
                    material_id, material_uuid, trans_type, quantity,
                    before_stock, after_stock, operator, remark
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                material_id,
                material['uuid_code'],
                'out',
                quantity,
                before_stock,
                after_stock,
                session.get('username'),
                remark
            ))

            db.execute(
                "UPDATE materials SET stock=? WHERE id=?",
                (after_stock, material_id)
            )

            success_count += 1

        db.commit()
        db.close()

        return jsonify({'success': True, 'count': success_count})

    except Exception as e:
        db.rollback()
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 操作日志 ============

@stock_bp.route('/logs', methods=['GET'])
@require_permission('log_view')
def get_logs():
    """获取操作日志"""
    db = get_db()
    q = request.args

    sql = "SELECT * FROM operation_logs WHERE 1=1"
    params = []

    if q.get('material_id'):
        sql += " AND material_id=?"
        params.append(q['material_id'])

    if q.get('operator'):
        sql += " AND operator LIKE ?"
        params.append(f"%{q.get('operator')}%")

    if q.get('action'):
        sql += " AND action=?"
        params.append(q['action'])

    if q.get('date_from'):
        sql += " AND created_at >= ?"
        params.append(q['date_from'])

    if q.get('date_to'):
        sql += " AND created_at <= ?"
        params.append(q['date_to'] + ' 23:59:59')

    sql += " ORDER BY created_at DESC LIMIT 500"

    rows = db.execute(sql, params).fetchall()
    db.close()

    result = []
    for r in rows:
        item = dict(r)
        # 解析 detail JSON
        if item.get('detail'):
            try:
                item['detail'] = json.loads(item['detail'])
            except:
                pass
        result.append(item)

    return jsonify(result)


@stock_bp.route('/logs/export', methods=['GET'])
@require_permission('log_export')
def export_logs():
    """导出操作日志 CSV"""
    db = get_db()
    q = request.args

    sql = "SELECT * FROM operation_logs WHERE 1=1"
    params = []

    if q.get('date_from'):
        sql += " AND created_at >= ?"
        params.append(q['date_from'])

    if q.get('date_to'):
        sql += " AND created_at <= ?"
        params.append(q['date_to'] + ' 23:59:59')

    sql += " ORDER BY created_at DESC"

    rows = db.execute(sql, params).fetchall()
    db.close()

    # 生成 CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', '时间', '操作人', '操作类型', '物料ID', '物料UUID', '详情'])

    for r in rows:
        detail = r['detail'] or ''
        try:
            detail = json.loads(detail)
            detail = str(detail)
        except:
            pass
        writer.writerow([
            r['id'],
            r['created_at'],
            r['operator'],
            r['action'],
            r['material_id'] or '',
            r['material_uuid'] or '',
            detail
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    response.headers['Content-Disposition'] = 'attachment; filename=operation_logs.csv'

    return response


# ============ 库存流水 ============

@stock_bp.route('/transactions', methods=['GET'])
@require_permission('log_view')
def get_transactions():
    """获取库存流水"""
    db = get_db()
    q = request.args

    material_id = q.get('material_id')

    if material_id:
        sql = "SELECT * FROM transactions WHERE material_id=? ORDER BY created_at DESC LIMIT 200"
        params = [material_id]
    else:
        sql = "SELECT * FROM transactions ORDER BY created_at DESC LIMIT 200"
        params = []

    rows = db.execute(sql, params).fetchall()
    db.close()

    result = []
    for r in rows:
        item = dict(r)
        for key in ['quantity', 'before_stock', 'after_stock']:
            if item.get(key) is not None:
                item[key] = float(item[key])
        result.append(item)

    return jsonify(result)


# ============ 仪表盘统计 ============

@stock_bp.route('/stats', methods=['GET'])
@require_login
def get_stats():
    """获取仪表盘统计数据"""
    db = get_db()

    # 物料总数
    total_materials = db.execute("SELECT COUNT(*) as cnt FROM materials").fetchone()['cnt']

    # 库存预警（低于阈值）
    threshold_row = db.execute("SELECT cfg_value FROM system_config WHERE cfg_key='stock_warn_threshold'").fetchone()
    threshold = int(threshold_row['cfg_value']) if threshold_row else 5
    low_stock_count = db.execute(
        "SELECT COUNT(*) as cnt FROM materials WHERE stock < ?",
        (threshold,)
    ).fetchone()['cnt']

    # 今日入库/领料统计
    today = datetime.now().strftime('%Y-%m-%d')

    in_today = db.execute(
        "SELECT COALESCE(SUM(quantity), 0) as total FROM transactions WHERE trans_type='in' AND created_at >= ?",
        (today,)
    ).fetchone()['total']

    out_today = db.execute(
        "SELECT COALESCE(SUM(quantity), 0) as total FROM transactions WHERE trans_type='out' AND created_at >= ?",
        (today,)
    ).fetchone()['total']

    # 最近操作日志
    recent_logs = db.execute(
        "SELECT * FROM operation_logs ORDER BY created_at DESC LIMIT 10"
    ).fetchall()

    db.close()

    return jsonify({
        'total_materials': total_materials,
        'low_stock_count': low_stock_count,
        'stock_warn_threshold': threshold,
        'today_in': float(in_today or 0),
        'today_out': float(out_today or 0),
        'recent_logs': [dict(r) for r in recent_logs]
    })


# ============ 辅助函数 ============

from datetime import datetime
