import uuid, os, io, datetime
from flask import Blueprint, request, jsonify, session, send_from_directory, current_app
from database import get_db
from config import Config

materials_bp = Blueprint('materials', __name__)

def require_login(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        return f(*args, **kwargs)
    return decorated

def require_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            return jsonify({'error': '权限不足'}), 403
        return f(*args, **kwargs)
    return decorated

def update_template(field_type, value):
    if not value:
        return
    db = get_db()
    db.execute('''INSERT INTO templates (field_type, value, use_count, last_used_at)
                  VALUES (?, ?, 1, datetime('now','localtime'))
                  ON CONFLICT(field_type, value)
                  DO UPDATE SET use_count=use_count+1, last_used_at=datetime('now','localtime')''',
               (field_type, value))
    db.commit()
    db.close()

def generate_barcode(material_code, mat_uuid):
    try:
        import barcode
        from barcode.writer import ImageWriter
        bc = barcode.get('code128', material_code, writer=ImageWriter())
        path = os.path.join(Config.DATA_DIR, f'bc_{mat_uuid}')
        bc.save(path)
        return f'bc_{mat_uuid}.png'
    except Exception as e:
        return ''

def generate_qrcode(material_code, mat_uuid):
    try:
        import qrcode
        qr = qrcode.make(material_code)
        path = os.path.join(Config.DATA_DIR, f'qr_{mat_uuid}.png')
        qr.save(path)
        return f'qr_{mat_uuid}.png'
    except Exception as e:
        return ''

@materials_bp.route('/api/materials', methods=['GET'])
@require_login
def list_materials():
    db = get_db()
    q = request.args
    sql = "SELECT * FROM materials WHERE 1=1"
    params = []
    for field in ['uuid','category','category2','category_item','name','spec','location','channel','purchase_chain']:
        v = q.get(field, '').strip()
        if v:
            sql += f" AND {field} LIKE ?"
            params.append(f'%{v}%')
    if q.get('material_code'):
        sql += " AND material_code=?"
        params.append(q['material_code'])
    if q.get('note1'):
        sql += " AND note1 LIKE ?"
        params.append(f"%{q['note1']}%")
    if q.get('created_by'):
        sql += " AND created_by=?"
        params.append(q['created_by'])
    if q.get('date_from'):
        sql += " AND created_at >= ?"
        params.append(q['date_from'])
    if q.get('date_to'):
        sql += " AND created_at <= ?"
        params.append(q['date_to'] + ' 23:59:59')
    sort = q.get('sort', 'newest')
    sort_map = {
        'uuid_asc': 'uuid ASC',
        'uuid_desc': 'uuid DESC',
        'seq_asc': 'seq ASC',
        'seq_desc': 'seq DESC',
        'name_asc': 'name ASC',
        'stock_asc': 'stock_qty ASC',
        'stock_desc': 'stock_qty DESC',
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
    return jsonify([dict(r) for r in rows])

@materials_bp.route('/api/materials', methods=['POST'])
@require_login
def create_material():
    data = request.get_json()
    required = ['name']
    for f in required:
        if not data.get(f, '').strip():
            return jsonify({'error': f'{f} 为必填项'}), 400
    mat_uuid = uuid.uuid4().hex[:8].upper()
    bc_file = generate_barcode(data.get('material_code', mat_uuid), mat_uuid)
    qr_file = generate_qrcode(data.get('material_code', mat_uuid), mat_uuid)
    db = get_db()
    try:
        max_seq = db.execute("SELECT MAX(seq) as m FROM materials").fetchone()['m'] or 0
        db.execute('''INSERT INTO materials
            (uuid, seq, material_code, category, category2, category_item, name, spec, stock_qty,
             unit_price, freight, location, note1, channel, purchase_chain, phone, purchase_links,
             barcode_path, qrcode_path, created_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
            mat_uuid, max_seq + 1, data.get('material_code', mat_uuid),
            data.get('category',''), data.get('category2',''), data.get('category_item',''),
            data.get('name',''), data.get('spec',''),
            int(data.get('stock_qty', 0)),
            float(data.get('unit_price', 0)), float(data.get('freight', 0)),
            data.get('location',''), data.get('note1',''),
            data.get('channel',''), data.get('purchase_chain',''),
            data.get('phone',''), data.get('purchase_links','[]'),
            bc_file, qr_file, session.get('username','')
        ))
        db.commit()
        for ft, fv in [('category', data.get('category','')), ('name', data.get('name','')), 
                       ('spec', data.get('spec','')), ('category2', data.get('category2','')),
                       ('category_item', data.get('category_item',''))]:
            if fv:
                update_template(ft, fv)
        mat_id = db.execute("SELECT id FROM materials WHERE uuid=?", (mat_uuid,)).fetchone()['id']
        db.close()
        return jsonify({'success': True, 'id': mat_id, 'uuid': mat_uuid})
    except Exception as e:
        db.close()
        return jsonify({'error': str(e)}), 500

@materials_bp.route('/api/materials/<int:mid>', methods=['GET'])
@require_login
def get_material(mid):
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    db.close()
    if not row:
        return jsonify({'error': '物料不存在'}), 404
    return jsonify(dict(row))

@materials_bp.route('/api/materials/<int:mid>', methods=['PUT'])
@require_login
def update_material(mid):
    role = session.get('role')
    if role not in ['admin', 'warehouse']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    db = get_db()
    db.execute('''UPDATE materials SET 
                 category=?, category2=?, category_item=?, name=?, spec=?,
                 material_code=?,
                 stock_qty=?, unit_price=?, freight=?, location=?,
                 note1=?, channel=?, purchase_chain=?, phone=?, purchase_links=?,
                 updated_at=datetime('now','localtime')
                 WHERE id=?''',
               (data.get('category',''), data.get('category2',''), data.get('category_item',''),
                data.get('name',''), data.get('spec',''),
                data.get('material_code',''),
                int(data.get('stock_qty', 0)), float(data.get('unit_price', 0)), 
                float(data.get('freight', 0)), data.get('location',''),
                data.get('note1',''), data.get('channel',''), data.get('purchase_chain',''),
                data.get('phone',''), data.get('purchase_links','[]'), mid))
    db.commit()
    db.close()
    return jsonify({'success': True})

@materials_bp.route('/api/materials/batch', methods=['PUT'])
@require_login
def batch_update_materials():
    role = session.get('role')
    if role not in ['admin', 'warehouse']:
        return jsonify({'error': '权限不足'}), 403
    data = request.get_json()
    ids = data.get('ids', [])
    updates = data.get('updates', {})
    if not ids:
        return jsonify({'error': '请选择要编辑的物料'}), 400
    db = get_db()
    allowed = ['category', 'category2', 'category_item', 'material_code', 'stock_qty', 'unit_price', 
               'freight', 'location', 'note1', 'channel', 'purchase_chain', 'phone', 'purchase_links']
    set_clause = ', '.join([f"{k}=?" for k in updates if k in allowed])
    if set_clause:
        set_clause += ", updated_at=datetime('now','localtime')"
        values = [updates.get(k) for k in updates if k in allowed]
        placeholders = ','.join(['?'] * len(ids))
        db.execute(f"UPDATE materials SET {set_clause} WHERE id IN ({placeholders})", values + ids)
        db.commit()
    db.close()
    return jsonify({'success': True, 'count': len(ids)})

@materials_bp.route('/api/materials/<int:mid>', methods=['DELETE'])
@require_login
def delete_material(mid):
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足，仅管理员可删除'}), 403
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': '物料不存在'}), 404
    db.execute("DELETE FROM materials WHERE id=?", (mid,))
    db.commit()
    db.close()
    return jsonify({'success': True})

@materials_bp.route('/api/materials/batch', methods=['DELETE'])
@require_login
def batch_delete_materials():
    if session.get('role') != 'admin':
        return jsonify({'error': '权限不足，仅管理员可批量删除'}), 403
    data = request.get_json()
    ids = data.get('ids', [])
    if not ids:
        return jsonify({'error': '请选择要删除的物料'}), 400
    db = get_db()
    placeholders = ','.join(['?'] * len(ids))
    db.execute(f"DELETE FROM materials WHERE id IN ({placeholders})", ids)
    db.commit()
    db.close()
    return jsonify({'success': True, 'count': len(ids)})

@materials_bp.route('/api/templates/<field_type>', methods=['GET'])
@require_login
def get_templates(field_type):
    db = get_db()
    q = request.args.get('q', '')
    sql = "SELECT value, use_count FROM templates WHERE field_type=?"
    params = [field_type]
    if q:
        sql += " AND value LIKE ?"
        params.append(f'%{q}%')
    sql += " ORDER BY use_count DESC, last_used_at DESC LIMIT 20"
    rows = db.execute(sql, params).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@materials_bp.route('/api/templates/<field_type>/<value>', methods=['DELETE'])
@require_login
@require_admin
def delete_template(field_type, value):
    db = get_db()
    db.execute("DELETE FROM templates WHERE field_type=? AND value=?", (field_type, value))
    db.commit()
    db.close()
    return jsonify({'success': True})

@materials_bp.route('/api/templates/<field_type>/merge', methods=['POST'])
@require_login
@require_admin
def merge_templates(field_type):
    """合并重复模板项"""
    data = request.get_json()
    source = data.get('source', '')
    target = data.get('target', '')
    if not source or not target:
        return jsonify({'error': '缺少源或目标值'}), 400
    db = get_db()
    # 更新使用次数
    db.execute("UPDATE templates SET use_count = use_count + (SELECT use_count FROM templates WHERE field_type=? AND value=?), last_used_at=datetime('now','localtime') WHERE field_type=? AND value=?", 
               (field_type, source, field_type, target))
    # 删除源项
    db.execute("DELETE FROM templates WHERE field_type=? AND value=?", (field_type, source))
    db.commit()
    db.close()
    return jsonify({'success': True})

@materials_bp.route('/api/templates/manage/<field_type>', methods=['GET'])
@require_login
def manage_templates(field_type):
    """获取指定类型的全部模板用于管理"""
    db = get_db()
    rows = db.execute("SELECT * FROM templates WHERE field_type=? ORDER BY use_count DESC", (field_type,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@materials_bp.route('/api/thumbnail/<int:mid>', methods=['POST'])
@require_login
def upload_thumbnail(mid):
    """上传缩略图 - 前端已裁切为标准1000x1000正方形图片"""
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'}), 400
    f = request.files['file']
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ['.jpg','.jpeg','.png','.gif','.webp']:
        return jsonify({'error': '不支持的图片格式'}), 400
    filename = f'thumb_{mid}_{uuid.uuid4().hex[:6]}{ext}'
    save_path = os.path.join(Config.UPLOAD_DIR, filename)
    try:
        from PIL import Image
        img = Image.open(f)
        # 前端已处理为标准1000x1000正方形，后端确保保存为标准尺寸
        if img.width != 1000 or img.height != 1000:
            img = img.resize((1000, 1000), Image.LANCZOS)
        img = img.convert('RGB')
        img.save(save_path, 'JPEG', quality=92, optimize=True)
    except Exception as e:
        # 如果PIL处理失败，直接保存原文件
        f.seek(0)
        f.save(save_path)
    db = get_db()
    db.execute("UPDATE materials SET thumbnail=? WHERE id=?", (filename, mid))
    db.execute("INSERT INTO thumbnail_history (material_id, file_path, uploaded_by) VALUES (?,?,?)",
               (mid, filename, session.get('username','')))
    db.commit()
    db.close()
    return jsonify({'success': True, 'filename': filename})

@materials_bp.route('/api/thumbnail/<int:mid>', methods=['GET'])
@require_login
def get_thumbnail_history(mid):
    db = get_db()
    rows = db.execute("SELECT * FROM thumbnail_history WHERE material_id=? ORDER BY uploaded_at DESC", (mid,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@materials_bp.route('/api/note2/<int:mid>', methods=['GET'])
@require_login
def get_note2(mid):
    db = get_db()
    rows = db.execute("SELECT * FROM note2_items WHERE material_id=? ORDER BY sort_order,id", (mid,)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])

@materials_bp.route('/api/note2/<int:mid>', methods=['POST'])
@require_login
def add_note2(mid):
    item_type = request.form.get('item_type', 'text')
    content = request.form.get('content', '')
    file_path = ''
    if item_type in ['image','file'] and 'file' in request.files:
        f = request.files['file']
        filename = f'note2_{mid}_{uuid.uuid4().hex[:8]}_{f.filename}'
        f.save(os.path.join(Config.UPLOAD_DIR, filename))
        file_path = filename
    db = get_db()
    db.execute("INSERT INTO note2_items (material_id, item_type, content, file_path) VALUES (?,?,?,?)",
               (mid, item_type, content, file_path))
    db.commit()
    db.close()
    return jsonify({'success': True})

@materials_bp.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(Config.UPLOAD_DIR, filename)

@materials_bp.route('/data/<path:filename>')
def serve_data(filename):
    return send_from_directory(Config.DATA_DIR, filename)
