import sqlite3
from config import Config

def get_db():
    conn = sqlite3.connect(Config.DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    # 用户表 - 角色：admin(管理员), warehouse(库管), picker(领料员), guest(访客)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'warehouse',
        created_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # 分类/名称/规格模板表
    c.execute('''CREATE TABLE IF NOT EXISTS templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        field_type TEXT NOT NULL,
        value TEXT NOT NULL,
        use_count INTEGER DEFAULT 0,
        last_used_at TEXT,
        UNIQUE(field_type, value)
    )''')

    # 物料主表
    c.execute('''CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uuid TEXT UNIQUE NOT NULL,
        seq INTEGER DEFAULT 0,
        material_code TEXT DEFAULT '',
        category TEXT NOT NULL DEFAULT '',
        category2 TEXT DEFAULT '',
        category_item TEXT DEFAULT '',
        name TEXT NOT NULL DEFAULT '',
        spec TEXT DEFAULT '',
        stock_qty INTEGER DEFAULT 0,
        unit_price REAL DEFAULT 0,
        freight REAL DEFAULT 0,
        location TEXT DEFAULT '',
        note1 TEXT DEFAULT '',
        thumbnail TEXT DEFAULT '',
        barcode_path TEXT DEFAULT '',
        qrcode_path TEXT DEFAULT '',
        channel TEXT DEFAULT '',
        purchase_chain TEXT DEFAULT '',
        phone TEXT DEFAULT '',
        purchase_links TEXT DEFAULT '[]',
        created_at TEXT DEFAULT (datetime('now','localtime')),
        updated_at TEXT DEFAULT (datetime('now','localtime')),
        created_by TEXT DEFAULT ''
    )''')
    # 迁移：为旧表添加 material_code 字段
    try:
        c.execute("SELECT material_code FROM materials LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE materials ADD COLUMN material_code TEXT DEFAULT ''")
        print("[DB] 已添加 material_code 字段到 materials 表")
    
    # 迁移：为旧表添加 phone 字段
    try:
        c.execute("SELECT phone FROM materials LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE materials ADD COLUMN phone TEXT DEFAULT ''")
        print("[DB] 已添加 phone 字段到 materials 表")
    
    # 迁移：为旧表添加 purchase_links 字段
    try:
        c.execute("SELECT purchase_links FROM materials LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE materials ADD COLUMN purchase_links TEXT DEFAULT '[]'")
        print("[DB] 已添加 purchase_links 字段到 materials 表")

    # 操作日志表
    c.execute('''CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        operation_type TEXT NOT NULL,
        material_id INTEGER,
        material_name TEXT,
        material_code TEXT,
        quantity INTEGER,
        operator TEXT,
        operated_at TEXT DEFAULT (datetime('now','localtime')),
        remark TEXT DEFAULT '',
        stock_before INTEGER DEFAULT 0,
        stock_after INTEGER DEFAULT 0
    )''')

    # 备注2（富文本附件）表
    c.execute('''CREATE TABLE IF NOT EXISTS note2_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_id INTEGER NOT NULL,
        item_type TEXT NOT NULL,
        content TEXT DEFAULT '',
        file_path TEXT DEFAULT '',
        sort_order INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (material_id) REFERENCES materials(id)
    )''')

    # 缩略图历史
    c.execute('''CREATE TABLE IF NOT EXISTS thumbnail_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_id INTEGER NOT NULL,
        file_path TEXT NOT NULL,
        uploaded_at TEXT DEFAULT (datetime('now','localtime')),
        uploaded_by TEXT DEFAULT ''
    )''')

    # 默认缩略图配置表
    c.execute('''CREATE TABLE IF NOT EXISTS default_thumbnails (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slot INTEGER NOT NULL UNIQUE,
        file_path TEXT DEFAULT '',
        is_system INTEGER DEFAULT 1,
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')
    # 初始化3个默认缩略图槽位
    c.execute("INSERT OR IGNORE INTO default_thumbnails (slot, file_path, is_system) VALUES (1, '', 1)")
    c.execute("INSERT OR IGNORE INTO default_thumbnails (slot, file_path, is_system) VALUES (2, '', 1)")
    c.execute("INSERT OR IGNORE INTO default_thumbnails (slot, file_path, is_system) VALUES (3, '', 1)")

    # 角色权限配置表
    c.execute('''CREATE TABLE IF NOT EXISTS role_permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL UNIQUE,
        permissions TEXT DEFAULT '{}',
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')
    # 初始化预置角色权限
    default_roles = {
        'admin': {
            'material_list_view': True, 'material_list_checkbox': True, 'material_list_batch': True,
            'material_list_sort': True, 'material_list_column': True, 'material_list_filter': True,
            'material_add': True, 'material_edit': True, 'material_delete': True,
            'stock_in': True, 'stock_out': True, 'stock_return': True,
            'log_view': True, 'user_manage': True,
            'admin_logo': True, 'admin_fields': True, 'admin_templates': True,
            'admin_thumbnails': True, 'admin_permissions': True
        },
        'warehouse': {
            'material_list_view': True, 'material_list_checkbox': True, 'material_list_batch': False,
            'material_list_sort': True, 'material_list_column': True, 'material_list_filter': True,
            'material_add': True, 'material_edit': True, 'material_delete': False,
            'stock_in': True, 'stock_out': True, 'stock_return': True,
            'log_view': True, 'user_manage': False,
            'admin_logo': False, 'admin_fields': False, 'admin_templates': False,
            'admin_thumbnails': False, 'admin_permissions': False
        },
        'picker': {
            'material_list_view': True, 'material_list_checkbox': False, 'material_list_batch': False,
            'material_list_sort': False, 'material_list_column': False, 'material_list_filter': False,
            'material_add': False, 'material_edit': False, 'material_delete': False,
            'stock_in': False, 'stock_out': True, 'stock_return': True,
            'log_view': False, 'user_manage': False,
            'admin_logo': False, 'admin_fields': False, 'admin_templates': False,
            'admin_thumbnails': False, 'admin_permissions': False
        },
        'guest': {
            'material_list_view': True, 'material_list_checkbox': False, 'material_list_batch': False,
            'material_list_sort': False, 'material_list_column': False, 'material_list_filter': False,
            'material_add': False, 'material_edit': False, 'material_delete': False,
            'stock_in': False, 'stock_out': False, 'stock_return': False,
            'log_view': False, 'user_manage': False,
            'admin_logo': False, 'admin_fields': False, 'admin_templates': False,
            'admin_thumbnails': False, 'admin_permissions': False
        },
        'custom': {
            'material_list_view': False, 'material_list_checkbox': False, 'material_list_batch': False,
            'material_list_sort': False, 'material_list_column': False, 'material_list_filter': False,
            'material_add': False, 'material_edit': False, 'material_delete': False,
            'stock_in': False, 'stock_out': False, 'stock_return': False,
            'log_view': False, 'user_manage': False,
            'admin_logo': False, 'admin_fields': False, 'admin_templates': False,
            'admin_thumbnails': False, 'admin_permissions': False
        }
    }
    import json
    for role, perms in default_roles.items():
        c.execute("INSERT OR IGNORE INTO role_permissions (role, permissions) VALUES (?, ?)",
                  (role, json.dumps(perms)))

    # 默认管理员账号
    c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")

    conn.commit()
    conn.close()
    print("[DB] 数据库初始化完成")

if __name__ == '__main__':
    init_db()
