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

    # 角色表（V3.2新增，支持自定义角色）
    c.execute('''CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        is_builtin INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')
    
    # 角色权限配置表（V3.2重构）
    # 检查是否存在旧结构（role TEXT列），需要重建
    c.execute("PRAGMA table_info(role_permissions)")
    columns = [row[1] for row in c.fetchall()]
    
    if 'role' in columns and 'role_id' not in columns:
        # 旧表结构：role TEXT, permissions TEXT - 需要迁移到新结构
        print("[DB] 检测到旧版 role_permissions 表，正在迁移...")
        # 读取旧数据
        c.execute("SELECT role, permissions FROM role_permissions")
        old_data = c.fetchall()
        
        # 创建新表
        c.execute('''CREATE TABLE role_permissions_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_id INTEGER NOT NULL,
            perm_key TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (role_id) REFERENCES roles(id)
        )''')
        
        # 角色名到ID映射
        role_name_to_id = {'admin': 1, '管理员': 1, 'warehouse': 2, '库管': 2, 
                          'picker': 3, '领料员': 3, 'guest': 4, '访客': 4}
        
        # 迁移数据到新表
        import json
        for role_name, perms_json in old_data:
            role_id = role_name_to_id.get(role_name, 1)
            try:
                perms = json.loads(perms_json) if perms_json else {}
                for perm_key, enabled in perms.items():
                    c.execute("INSERT INTO role_permissions_new (role_id, perm_key, enabled) VALUES (?, ?, ?)",
                              (role_id, perm_key, 1 if enabled else 0))
            except:
                pass
        
        # 删除旧表，重命名新表
        c.execute("DROP TABLE role_permissions")
        c.execute("ALTER TABLE role_permissions_new RENAME TO role_permissions")
        print("[DB] role_permissions 表迁移完成")
    else:
        # 新表结构或表不存在，确保表存在
        c.execute('''CREATE TABLE IF NOT EXISTS role_permissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role_id INTEGER NOT NULL,
            perm_key TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (role_id) REFERENCES roles(id)
        )''')
    
    # 初始化内置角色
    builtin_roles = [
        (1, '管理员', 1),
        (2, '库管', 1),
        (3, '领料员', 1),
        (4, '访客', 1)
    ]
    for rid, name, builtin in builtin_roles:
        c.execute("INSERT OR IGNORE INTO roles (id, name, is_builtin) VALUES (?, ?, ?)", (rid, name, builtin))
    
    # 初始化预定义权限键到 roles 表的映射
    default_perms = {
        1: ['material_view', 'material_add', 'material_edit', 'material_delete',
            'stock_in', 'stock_out', 'stock_return', 'batch_operate',
            'log_view', 'log_export', 'user_manage', 'role_manage', 'admin_config'],
        2: ['material_view', 'material_add', 'material_edit',
            'stock_in', 'stock_out', 'stock_return', 'batch_operate', 'log_view'],
        3: ['material_view', 'stock_out', 'stock_return'],
        4: ['material_view']
    }
    # 清除旧权限数据
    c.execute("DELETE FROM role_permissions")
    for role_id, perms in default_perms.items():
        for perm in perms:
            c.execute("INSERT OR IGNORE INTO role_permissions (role_id, perm_key, enabled) VALUES (?, ?, 1)", (role_id, perm))
    # 库存流水表（V3.2新增）
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_id INTEGER NOT NULL,
        material_uuid TEXT,
        trans_type TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        before_stock INTEGER DEFAULT 0,
        after_stock INTEGER DEFAULT 0,
        operator TEXT,
        remark TEXT DEFAULT '',
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (material_id) REFERENCES materials(id)
    )''')
    
    # 系统配置表（V3.2新增）
    c.execute('''CREATE TABLE IF NOT EXISTS system_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cfg_key TEXT NOT NULL UNIQUE,
        cfg_value TEXT DEFAULT '',
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')
    # 初始化默认配置
    default_configs = [
        ('stock_warn_threshold', '5'),
        ('logo_path', ''),
        ('system_name', '物料管理系统')
    ]
    for key, value in default_configs:
        c.execute("INSERT OR IGNORE INTO system_config (cfg_key, cfg_value) VALUES (?, ?)", (key, value))

    # 修改 users 表：添加 role_id 和 real_name（V3.2迁移）
    try:
        c.execute("SELECT role_id FROM users LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE users ADD COLUMN role_id INTEGER DEFAULT 1")
        # 迁移旧role到新的role_id
        role_name_to_id = {'admin': 1, 'warehouse': 2, 'picker': 3, 'guest': 4}
        for name, rid in role_name_to_id.items():
            c.execute("UPDATE users SET role_id=? WHERE role=?", (rid, name))
    
    try:
        c.execute("SELECT real_name FROM users LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE users ADD COLUMN real_name TEXT DEFAULT ''")
    
    # 迁移：为旧表添加 avatar 字段
    try:
        c.execute("SELECT avatar FROM users LIMIT 1")
    except sqlite3.OperationalError:
        c.execute("ALTER TABLE users ADD COLUMN avatar TEXT DEFAULT ''")
        print("[DB] 已添加 avatar 字段到 users 表")
    
    # 默认管理员账号（V3.2，使用 role_id）
    c.execute("INSERT OR IGNORE INTO users (username, password, role_id, real_name) VALUES ('admin', 'admin123', 1, '管理员')")

    conn.commit()
    conn.close()
    print("[DB] 数据库初始化完成")

if __name__ == '__main__':
    init_db()
