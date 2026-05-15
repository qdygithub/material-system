"""
物料管理路由
设计手册版本：V3.4+
"""
import uuid, os, io, json, datetime
from functools import wraps
from decimal import Decimal
from flask import Blueprint, request, jsonify, session, send_from_directory
from database import get_db
from config import Config

materials_bp = Blueprint('materials', __name__, url_prefix='/api')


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


def check_permission(perm):
    """检查权限"""
    if 'admin_config' in session.get('permissions', []):
        return True
    return perm in session.get('permissions', [])


# ============ 物料列表 ============

@materials_bp.route('/materials', methods=['GET'])
@require_login
def list_materials():
    """获取物料列表"""
    db = get_db()
    q = request.args

    sql = "SELECT * FROM materials WHERE 1=1"
    params = []

    # 搜索条件
    search_fields = ['category', 'sub_category', 'name', 'spec', 'location', 'channel', 'material_code']
    for field in search_fields:
        v = q.get(field, '').strip()
        if v:
            sql += f" AND {field} LIKE ?"
            params.append(f'%{v}%')

    if q.get('item_name'):
        sql += " AND item_name LIKE ?"
        params.append(f"%{q.get('item_name')}%")

    if q.get('remark1'):
        sql += " AND remark1 LIKE ?"
        params.append(f"%{q.get('remark1')}%")

    if q.get('created_by'):
        sql += " AND created_by=?"
        params.append(q['created_by'])

    if q.get('date_from'):
        sql += " AND created_at >= ?"
        params.append(q['date_from'])

    if q.get('date_to'):
        sql += " AND created_at <= ?"
        params.append(q['date_to'] + ' 23:59:59')

    # 排序
    sort = q.get('sort', 'newest')
    sort_map = {
        'uuid_asc': 'uuid_code ASC',
        'uuid_desc': 'uuid_code DESC',
        'code_asc': 'material_code ASC',
        'code_desc': 'material_code DESC',
        'name_asc': 'name ASC',
        'name_desc': 'name DESC',
        'stock_asc': 'stock ASC',
        'stock_desc': 'stock DESC',
        'price_asc': 'unit_price ASC',
        'price_desc': 'unit_price DESC',
        'oldest': 'id ASC',
        'newest': 'id DESC',
        'created_asc': 'created_at ASC',
        'created_desc': 'created_at DESC',
    }
    sql += " ORDER BY " + sort_map.get(sort, 'id DESC')

    rows = db.execute(sql, params).fetchall()
    db.close()

    # 转换 Decimal 类型
    result = []
    for r in rows:
        item = dict(r)
        # 转换 Decimal 字段
        for key in ['stock', 'unit_price', 'freight']:
            if item.get(key) is not None:
                item[key] = float(item[key])
        result.append(item)

    return jsonify(result)


# ============ 新增物料 ============

@materials_bp.route('/materials', methods=['POST'])
@require_permission('material_add')
def create_material():
    """新增物料"""
    data = request.get_json() or {}

    # 必填验证
    if not data.get('name', '').strip():
        return jsonify({'error': '物料名称不能为空'}), 400
    if not data.get('category', '').strip():
        return jsonify({'error': '一级分类不能为空'}), 400
    if not data.get('sub_category', '').strip():
        return jsonify({'error': '二级分类不能为空'}), 400
    if not data.get('spec', '').strip():
        return jsonify({'error': '规格型号不能为空'}), 400

    db = get_db()

    # 生成 UUID
    mat_uuid = uuid.uuid4().hex[:8].upper()

    # 处理物料编码
    code_mode = data.get('code_mode', 'auto')
    material_code = data.get('material_code', '').strip()

    if code_mode == 'auto':
        # 自动生成：2位年份 + 4位流水
        year = datetime.datetime.now().year % 100
        max_seq = db.execute(
            "SELECT MAX(CAST(SUBSTR(material_code, 3) AS INTEGER)) as m FROM materials WHERE material_code LIKE ?",
            (f'{year:02d}%',)
        ).fetchone()['m'] or 0
        material_code = f'{year:02d}{(max_seq + 1):04d}'
    else:
        # 自定义编码：检查唯一性
        if not material_code:
            db.close()
            return jsonify({'error': '自定义编码模式下物料编码不能为空'}), 400
        existing = db.execute("SELECT id FROM materials WHERE material_code=?", (material_code,)).fetchone()
        if existing:
            db.close()
            return jsonify({'error': '物料编码已存在'}), 400

    # 生成条码和二维码
    bc_file = generate_barcode(material_code, mat_uuid)
    qr_file = generate_qrcode(material_code, mat_uuid)

    # 处理购买链接
    purchase_link = data.get('purchase_link')
    if purchase_link and isinstance(purchase_link, list):
        purchase_link = json.dumps(purchase_link[:5], ensure_ascii=False)  # 最多5条

    try:
        cursor = db.execute('''
            INSERT INTO materials (
                uuid_code, code_mode, material_code, category, sub_category, item_name,
                name, spec, stock, unit, unit_price, freight, location, phone, channel,
                purchase_link, thumb, barcode_path, qrcode_path, remark1,
                extra_fields, created_by, updated_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            mat_uuid,
            code_mode,
            material_code,
            data.get('category', ''),
            data.get('sub_category', ''),
            data.get('item_name') or None,
            data.get('name', ''),
            data.get('spec', ''),
            float(data.get('stock', 0)),
            data.get('unit', '个'),
            float(data['unit_price']) if data.get('unit_price') else None,
            float(data['freight']) if data.get('freight') else None,
            data.get('location') or None,
            data.get('phone') or None,
            data.get('channel') or None,
            purchase_link,
            data.get('thumb') or None,
            bc_file,
            qr_file,
            data.get('remark1') or None,
            data.get('extra_fields'),
            session.get('username'),
            session.get('username')
        ))
        mat_id = cursor.lastrowid

        # 更新模板联想
        for ft, fv in [
            ('category', data.get('category')),
            ('sub_category', data.get('sub_category')),
            ('name', data.get('name')),
            ('spec', data.get('spec')),
            ('item_name', data.get('item_name'))
        ]:
            if fv:
                update_template(ft, fv)

        db.commit()
        db.close()

        # 记录操作日志
        _log_operation(session.get('username'), 'material_create', {
            'id': mat_id, 'name': data.get('name'), 'material_code': material_code
        })

        return jsonify({'success': True, 'id': mat_id, 'uuid': mat_uuid, 'material_code': material_code})
    except Exception as e:
        db.close()
        return jsonify({'error': str(e)}), 500


# ============ 物料详情 ============

@materials_bp.route('/materials/<int:mid>', methods=['GET'])
@require_login
def get_material(mid):
    """获取物料详情"""
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    db.close()

    if not row:
        return jsonify({'error': '物料不存在'}), 404

    item = dict(row)
    # 转换 Decimal
    for key in ['stock', 'unit_price', 'freight']:
        if item.get(key) is not None:
            item[key] = float(item[key])

    return jsonify(item)


# ============ 编辑物料 ============

@materials_bp.route('/materials/<int:mid>', methods=['PUT'])
@require_permission('material_edit')
def update_material(mid):
    """编辑物料"""
    data = request.get_json() or {}

    db = get_db()

    # 检查物料是否存在
    row = db.execute("SELECT id, material_code FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404

    old_code = row['material_code']

    # 处理物料编码
    code_mode = data.get('code_mode', 'auto')
    material_code = data.get('material_code', '').strip()

    if code_mode == 'custom' and material_code:
        # 自定义编码：检查唯一性
        if material_code != old_code:
            existing = db.execute("SELECT id FROM materials WHERE material_code=? AND id!=?", 
                                 (material_code, mid)).fetchone()
            if existing:
                db.close()
                return jsonify({'error': '物料编码已存在'}), 400

    # 处理购买链接
    purchase_link = data.get('purchase_link')
    if purchase_link and isinstance(purchase_link, list):
        purchase_link = json.dumps(purchase_link[:5], ensure_ascii=False)

    db.execute('''
        UPDATE materials SET
            code_mode=?, material_code=?, category=?, sub_category=?, item_name=?,
            name=?, spec=?, unit=?, unit_price=?, freight=?, location=?,
            phone=?, channel=?, purchase_link=?, remark1=?, extra_fields=?,
            updated_by=?, updated_at=datetime('now','localtime')
        WHERE id=?
    ''', (
        code_mode,
        material_code,
        data.get('category', ''),
        data.get('sub_category', ''),
        data.get('item_name') or None,
        data.get('name', ''),
        data.get('spec', ''),
        data.get('unit', '个'),
        float(data['unit_price']) if data.get('unit_price') else None,
        float(data['freight']) if data.get('freight') else None,
        data.get('location') or None,
        data.get('phone') or None,
        data.get('channel') or None,
        purchase_link,
        data.get('remark1') or None,
        data.get('extra_fields'),
        session.get('username'),
        mid
    ))

    db.commit()
    db.close()

    _log_operation(session.get('username'), 'material_update', {
        'id': mid, 'name': data.get('name')
    })

    return jsonify({'success': True})


# ============ 删除物料 ============

@materials_bp.route('/materials/<int:mid>', methods=['DELETE'])
@require_permission('material_delete')
def delete_material(mid):
    """删除物料"""
    db = get_db()

    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404

    material_name = row['name']

    # 删除关联文件
    _delete_material_files(row)

    # 删除物料
    db.execute("DELETE FROM materials WHERE id=?", (mid,))
    db.commit()
    db.close()

    _log_operation(session.get('username'), 'material_delete', {
        'id': mid, 'name': material_name
    })

    return jsonify({'success': True})


# ============ 批量操作 ============

@materials_bp.route('/materials/batch', methods=['PUT'])
@require_permission('batch_operate')
def batch_update_materials():
    """批量编辑物料"""
    data = request.get_json() or {}
    ids = data.get('ids', [])
    updates = data.get('updates', {})

    if not ids:
        return jsonify({'error': '请选择要编辑的物料'}), 400

    # 允许批量更新的字段
    allowed = [
        'category', 'sub_category', 'item_name', 'unit', 'unit_price', 
        'freight', 'location', 'channel', 'remark1'
    ]

    set_items = []
    values = []
    for k, v in updates.items():
        if k in allowed:
            set_items.append(f"{k}=?")
            values.append(v)

    if set_items:
        set_items.append("updated_at=datetime('now','localtime')")
        set_items.append("updated_by=?")
        values.append(session.get('username'))
        values.extend(ids)

        db = get_db()
        placeholders = ','.join(['?'] * len(ids))
        db.execute(f"UPDATE materials SET {', '.join(set_items)} WHERE id IN ({placeholders})", values)
        db.commit()
        db.close()

    return jsonify({'success': True, 'count': len(ids)})


@materials_bp.route('/materials/batch', methods=['DELETE'])
@require_permission('material_delete')
def batch_delete_materials():
    """批量删除物料"""
    data = request.get_json() or {}
    ids = data.get('ids', [])

    if not ids:
        return jsonify({'error': '请选择要删除的物料'}), 400

    db = get_db()

    # 获取物料信息用于删除文件
    rows = db.execute(f"SELECT * FROM materials WHERE id IN ({','.join(['?']*len(ids))})", ids).fetchall()
    for row in rows:
        _delete_material_files(dict(row))

    # 删除物料
    db.execute(f"DELETE FROM materials WHERE id IN ({','.join(['?']*len(ids))})", ids)
    db.commit()
    db.close()

    _log_operation(session.get('username'), 'material_batch_delete', {'ids': ids})

    return jsonify({'success': True, 'count': len(ids)})


# ============ 缩略图管理 ============

@materials_bp.route('/materials/<int:mid>/thumbnail', methods=['POST'])
@require_permission('material_edit')
def upload_thumbnail(mid):
    """上传缩略图"""
    # 支持 base64 和文件上传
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

            filename = f'thumb_{mid}_{uuid.uuid4().hex[:6]}.jpg'
            save_path = os.path.join(Config.UPLOAD_DIR, filename)
            img.save(save_path, 'JPEG', quality=85)
        except Exception as e:
            return jsonify({'error': f'图片处理失败: {str(e)}'}), 500
    elif 'file' in request.files:
        f = request.files['file']
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            return jsonify({'error': '不支持的图片格式'}), 400
        filename = f'thumb_{mid}_{uuid.uuid4().hex[:6]}{ext}'
        save_path = os.path.join(Config.UPLOAD_DIR, filename)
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
        return jsonify({'error': '未上传文件'}), 400

    # 更新数据库，记录历史
    db = get_db()
    old_thumb = db.execute("SELECT thumb, thumb_history FROM materials WHERE id=?", (mid,)).fetchone()

    if old_thumb and old_thumb['thumb']:
        # 添加到历史
        history = json.loads(old_thumb['thumb_history'] or '[]')
        history.append(old_thumb['thumb'])
        # 保留最近10个历史
        history = history[-10:]
        db.execute("UPDATE materials SET thumb=?, thumb_history=? WHERE id=?",
                   (filename, json.dumps(history), mid))
    else:
        db.execute("UPDATE materials SET thumb=? WHERE id=?", (filename, mid))

    db.commit()
    db.close()

    return jsonify({'success': True, 'filename': filename})


@materials_bp.route('/materials/<int:mid>/thumbnail/history', methods=['GET'])
@require_login
def get_thumbnail_history(mid):
    """获取缩略图历史"""
    db = get_db()
    row = db.execute("SELECT thumb, thumb_history FROM materials WHERE id=?", (mid,)).fetchone()
    db.close()

    if not row:
        return jsonify({'error': '物料不存在'}), 404

    history = json.loads(row['thumb_history'] or '[]')
    return jsonify({'current': row['thumb'], 'history': history})


@materials_bp.route('/materials/<int:mid>/thumbnail/<path:filename>', methods=['PUT'])
@require_permission('material_edit')
def use_thumbnail_history(mid, filename):
    """使用历史缩略图"""
    db = get_db()
    db.execute("UPDATE materials SET thumb=? WHERE id=?", (filename, mid))
    db.commit()
    db.close()
    return jsonify({'success': True})


# ============ 备注2管理 ============

@materials_bp.route('/note2/<int:mid>', methods=['GET'])
@require_login
def get_note2(mid):
    """获取备注2"""
    db = get_db()
    rows = db.execute(
        "SELECT * FROM note2_items WHERE material_id=? ORDER BY id",
        (mid,)
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@materials_bp.route('/note2/<int:mid>', methods=['POST'])
@require_permission('material_edit')
def save_note2(mid):
    """保存备注2"""
    data = request.get_json() or {}
    content = data.get('content', '')
    files = data.get('files', [])

    db = get_db()

    # 检查是否已有备注2记录
    existing = db.execute("SELECT id FROM note2_items WHERE material_id=?", (mid,)).fetchone()

    if existing:
        # 更新
        db.execute(
            "UPDATE note2_items SET content=?, files=? WHERE material_id=?",
            (content, json.dumps(files) if files else None, mid)
        )
        note2_id = existing['id']
    else:
        # 新增
        cursor = db.execute(
            "INSERT INTO note2_items (material_id, content, files) VALUES (?, ?, ?)",
            (mid, content, json.dumps(files) if files else None)
        )
        note2_id = cursor.lastrowid

        # 更新物料的 remark2_ref
        db.execute("UPDATE materials SET remark2_ref=? WHERE id=?", (note2_id, mid))

    db.commit()
    db.close()

    return jsonify({'success': True, 'id': note2_id})


# ============ 模板联想 ============

@materials_bp.route('/templates/<field_type>', methods=['GET'])
@require_login
def get_templates(field_type):
    """获取模板联想"""
    db = get_db()
    q = request.args.get('q', '')

    sql = "SELECT value, use_count FROM templates WHERE type=?"
    params = [field_type]

    if q:
        sql += " AND value LIKE ?"
        params.append(f'%{q}%')

    sql += " ORDER BY use_count DESC LIMIT 20"
    rows = db.execute(sql, params).fetchall()
    db.close()

    return jsonify([dict(r) for r in rows])


@materials_bp.route('/templates/use', methods=['POST'])
@require_login
def use_template():
    """使用模板，增加计数"""
    data = request.get_json() or {}
    field_type = data.get('type')
    value = data.get('value')

    if not field_type or not value:
        return jsonify({'error': '参数错误'}), 400

    update_template(field_type, value)
    return jsonify({'success': True})


# ============ 辅助函数 ============

def update_template(field_type, value):
    """更新模板使用次数"""
    if not value:
        return
    db = get_db()
    db.execute('''
        INSERT INTO templates (type, value, use_count)
        VALUES (?, ?, 1)
        ON CONFLICT(type, value) DO UPDATE SET use_count=use_count+1
    ''', (field_type, value))
    db.commit()
    db.close()


def generate_barcode(material_code, mat_uuid):
    """生成条形码"""
    try:
        import barcode
        from barcode.writer import ImageWriter
        bc = barcode.get('code128', material_code, writer=ImageWriter())
        path = os.path.join(Config.UPLOAD_DIR, f'bc_{mat_uuid}')
        bc.save(path)
        return f'bc_{mat_uuid}.png'
    except Exception as e:
        print(f"条码生成失败: {e}")
        return ''


def generate_qrcode(material_code, mat_uuid):
    """生成二维码"""
    try:
        import qrcode
        qr = qrcode.make(material_code)
        path = os.path.join(Config.UPLOAD_DIR, f'qr_{mat_uuid}.png')
        qr.save(path)
        return f'qr_{mat_uuid}.png'
    except Exception as e:
        print(f"二维码生成失败: {e}")
        return ''


def _delete_material_files(material):
    """删除物料关联的文件"""
    files_to_delete = []

    if material.get('thumb'):
        files_to_delete.append(material['thumb'])

    if material.get('thumb_history'):
        try:
            history = json.loads(material['thumb_history'])
            files_to_delete.extend(history)
        except:
            pass

    if material.get('barcode_path'):
        files_to_delete.append(material['barcode_path'])

    if material.get('qrcode_path'):
        files_to_delete.append(material['qrcode_path'])

    for filename in files_to_delete:
        path = os.path.join(Config.UPLOAD_DIR, filename)
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except:
                pass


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
