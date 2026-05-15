"""
数据库初始化与操作模块
设计手册版本：V3.4+
"""

import sqlite3
from decimal import Decimal
from config import Config


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(Config.DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """
    数据库初始化 - V3.4 完整表结构
    """
    conn = get_db()
    c = conn.cursor()

    # ========== 1. 角色表 (roles) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        name TEXT NOT NULL UNIQUE,
        is_builtin INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # ========== 2. 用户表 (users) - V3.4 重构 ==========
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        real_name TEXT NOT NULL DEFAULT '',
        role_id INTEGER REFERENCES roles(id),
        avatar TEXT DEFAULT NULL,
        remark TEXT DEFAULT '',
        created_at TEXT DEFAULT (datetime('now','localtime')),
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # ========== 3. 物料主表 (materials) - V3.4 完整结构 ==========
    c.execute('''CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        uuid_code TEXT UNIQUE NOT NULL,
        code_mode TEXT DEFAULT 'auto',
        material_code TEXT UNIQUE,
        category TEXT NOT NULL DEFAULT '',
        sub_category TEXT DEFAULT '',
        item_name TEXT DEFAULT NULL,
        name TEXT NOT NULL DEFAULT '',
        spec TEXT DEFAULT '',
        stock NUMERIC(10,2) DEFAULT 0.00,
        unit TEXT DEFAULT '个',
        unit_price NUMERIC(10,2) DEFAULT NULL,
        freight NUMERIC(10,2) DEFAULT NULL,
        location TEXT DEFAULT NULL,
        phone TEXT DEFAULT NULL,
        channel TEXT DEFAULT NULL,
        purchase_link TEXT DEFAULT NULL,
        thumb TEXT DEFAULT NULL,
        thumb_history TEXT DEFAULT NULL,
        barcode_path TEXT DEFAULT NULL,
        qrcode_path TEXT DEFAULT NULL,
        remark1 TEXT DEFAULT NULL,
        remark2_ref INTEGER DEFAULT NULL,
        extra_fields TEXT DEFAULT NULL,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        created_by TEXT DEFAULT '',
        updated_at TEXT DEFAULT (datetime('now','localtime')),
        updated_by TEXT DEFAULT ''
    )''')

    # ========== 4. 库存流水表 (transactions) - V3.4 新增 ==========
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        material_id INTEGER NOT NULL,
        material_uuid TEXT,
        trans_type TEXT NOT NULL,
        quantity NUMERIC(10,2) NOT NULL,
        before_stock NUMERIC(10,2) DEFAULT 0.00,
        after_stock NUMERIC(10,2) DEFAULT 0.00,
        operator TEXT,
        thumb TEXT DEFAULT NULL,
        remark TEXT DEFAULT '',
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (material_id) REFERENCES materials(id)
    )''')

    # ========== 5. 角色权限表 (role_permissions) - V3.4 重构 ==========
    c.execute('''CREATE TABLE IF NOT EXISTS role_permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        role_id INTEGER NOT NULL,
        perm_key TEXT NOT NULL,
        enabled INTEGER DEFAULT 1,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (role_id) REFERENCES roles(id)
    )''')

    # ========== 6. 备注2附件表 (note2_items) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS note2_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        material_id INTEGER NOT NULL,
        content TEXT DEFAULT NULL,
        files TEXT DEFAULT NULL,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (material_id) REFERENCES materials(id)
    )''')

    # ========== 7. 模板联想表 (templates) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS templates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        type TEXT NOT NULL,
        value TEXT NOT NULL,
        use_count INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        UNIQUE(tenant_id, type, value)
    )''')

    # ========== 8. 操作日志表 (operation_logs) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        material_id INTEGER DEFAULT NULL,
        material_uuid TEXT DEFAULT NULL,
        operator TEXT,
        action TEXT NOT NULL,
        detail TEXT DEFAULT NULL,
        created_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # ========== 9. 系统配置表 (system_config) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS system_config (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        cfg_key TEXT NOT NULL UNIQUE,
        cfg_value TEXT DEFAULT '',
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # ========== 10. 默认缩略图表 (default_thumbnails) ==========
    c.execute('''CREATE TABLE IF NOT EXISTS default_thumbnails (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT DEFAULT 'default_tenant',
        slot INTEGER NOT NULL UNIQUE,
        file_path TEXT DEFAULT '',
        is_system INTEGER DEFAULT 1,
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    )''')

    # ========== 11. 数据迁移与初始化（必须在创建索引之前） ==========
    _migrate_and_initialize(c)

    conn.commit()

    # ========== 12. 索引创建（迁移后执行） ==========
    # materials 表索引
    c.execute('CREATE INDEX IF NOT EXISTS idx_materials_uuid ON materials(uuid_code)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_materials_code ON materials(material_code)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_materials_category ON materials(category)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_materials_subcat ON materials(sub_category)')

    # transactions 表索引
    c.execute('CREATE INDEX IF NOT EXISTS idx_trans_material ON transactions(material_id)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_trans_uuid ON transactions(material_uuid)')

    # users 表索引
    c.execute('CREATE INDEX IF NOT EXISTS idx_users_role ON users(role_id)')

    # ========== 13. 触发器创建 - 更新时间自动刷新 ==========
    trigger_sql = '''
    CREATE TRIGGER IF NOT EXISTS update_materials_ts 
    AFTER UPDATE ON materials
    FOR EACH ROW
    BEGIN
        UPDATE materials SET updated_at = CURRENT_TIMESTAMP WHERE id = OLD.id;
    END;
    '''
    try:
        c.execute(trigger_sql)
    except sqlite3.OperationalError:
        pass  # 触发器已存在

    trigger_sql2 = '''
    CREATE TRIGGER IF NOT EXISTS update_users_ts 
    AFTER UPDATE ON users
    FOR EACH ROW
    BEGIN
        UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = OLD.id;
    END;
    '''
    try:
        c.execute(trigger_sql2)
    except sqlite3.OperationalError:
        pass

    trigger_sql3 = '''
    CREATE TRIGGER IF NOT EXISTS update_roles_ts 
    AFTER UPDATE ON roles
    FOR EACH ROW
    BEGIN
        UPDATE roles SET updated_at = CURRENT_TIMESTAMP WHERE id = OLD.id;
    END;
    '''
    try:
        c.execute(trigger_sql3)
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()
    print("[DB] 数据库初始化完成 (V3.4)")


def _migrate_and_initialize(c):
    """
    数据迁移与初始化
    从旧版本迁移数据到 V3.4 结构
    """
    # ----- 初始化内置角色 -----
    builtin_roles = [
        (1, '管理员', 1),
        (2, '库管', 1),
        (3, '领料员', 1),
        (4, '访客', 1)
    ]
    for rid, name, builtin in builtin_roles:
        c.execute("INSERT OR IGNORE INTO roles (id, name, is_builtin) VALUES (?, ?, ?)", (rid, name, builtin))

    # ----- 初始化预定义权限键 -----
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
            c.execute("INSERT OR IGNORE INTO role_permissions (role_id, perm_key, enabled) VALUES (?, ?, 1)",
                       (role_id, perm))

    # ----- 初始化系统配置 -----
    default_configs = [
        ('stock_warn_threshold', '5'),
        ('logo_path', ''),
        ('system_name', '物料管理系统'),
        ('default_thumb_1', ''),
        ('default_thumb_2', ''),
        ('default_thumb_3', '')
    ]
    for key, value in default_configs:
        c.execute("INSERT OR IGNORE INTO system_config (cfg_key, cfg_value) VALUES (?, ?)", (key, value))

    # ----- 初始化默认缩略图槽位 -----
    for slot in [1, 2, 3]:
        c.execute("INSERT OR IGNORE INTO default_thumbnails (slot, file_path, is_system) VALUES (?, '', 1)", (slot,))

    # ----- 检测并执行旧数据迁移 -----
    _migrate_from_old_version(c)


def _migrate_from_old_version(c):
    """
    从旧版本迁移数据
    检测旧表结构并迁移数据
    """
    # 检查旧版 users 表的 role 列
    c.execute("PRAGMA table_info(users)")
    user_cols = [row[1] for row in c.fetchall()]

    # 检查旧版 materials 表
    c.execute("PRAGMA table_info(materials)")
    material_cols = [row[1] for row in c.fetchall()]

    # ----- 迁移 users 表 -----
    if 'role' in user_cols and 'role_id' not in user_cols:
        print("[DB] 检测到旧版 users 表，正在迁移...")
        # 迁移旧role到新的role_id
        role_name_to_id = {
            'admin': 1, '管理员': 1,
            'warehouse': 2, '库管': 2,
            'picker': 3, '领料员': 3,
            'guest': 4, '访客': 4,
            'operator': 2  # 旧operator映射为库管
        }
        for name, rid in role_name_to_id.items():
            c.execute("UPDATE users SET role_id=? WHERE role=?", (rid, name))
        # 添加新字段
        try:
            c.execute("ALTER TABLE users ADD COLUMN tenant_id TEXT DEFAULT 'default_tenant'")
        except:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN remark TEXT DEFAULT ''")
        except:
            pass
        print("[DB] users 表迁移完成")

    # ----- 添加 avatar 字段（如果不存在）-----
    c.execute("PRAGMA table_info(users)")
    user_cols = [row[1] for row in c.fetchall()]
    if 'avatar' not in user_cols:
        try:
            c.execute("ALTER TABLE users ADD COLUMN avatar TEXT DEFAULT NULL")
            print("[DB] users 表添加 avatar 字段完成")
        except:
            pass

    # ----- 迁移 materials 表 -----
    if 'stock_qty' in material_cols and 'stock' not in material_cols:
        print("[DB] 检测到旧版 materials 表，正在迁移...")
        # 旧字段映射
        # stock_qty INTEGER -> stock NUMERIC(10,2)
        # category -> category (保持)
        # category2 -> sub_category
        # category_item -> item_name
        # thumbnail -> thumb
        # note1 -> remark1
        # uuid -> uuid_code

        # 添加新字段
        try:
            c.execute("ALTER TABLE materials ADD COLUMN tenant_id TEXT DEFAULT 'default_tenant'")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN uuid_code TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN code_mode TEXT DEFAULT 'auto'")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN material_code TEXT UNIQUE")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN sub_category TEXT DEFAULT ''")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN item_name TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN stock NUMERIC(10,2) DEFAULT 0.00")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN unit TEXT DEFAULT '个'")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN freight NUMERIC(10,2) DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN thumb TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN thumb_history TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN remark1 TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN remark2_ref INTEGER DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN extra_fields TEXT DEFAULT NULL")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN created_by TEXT DEFAULT ''")
        except:
            pass
        try:
            c.execute("ALTER TABLE materials ADD COLUMN updated_by TEXT DEFAULT ''")
        except:
            pass

        # 迁移数据
        # 1. uuid -> uuid_code
        try:
            c.execute("UPDATE materials SET uuid_code = uuid WHERE uuid_code IS NULL OR uuid_code = ''")
        except:
            pass

        # 2. category2 -> sub_category
        try:
            c.execute("UPDATE materials SET sub_category = category2 WHERE category2 IS NOT NULL AND category2 != ''")
        except:
            pass

        # 3. stock_qty -> stock (转为NUMERIC)
        try:
            c.execute("UPDATE materials SET stock = CAST(stock_qty AS NUMERIC(10,2)) WHERE stock IS NULL OR stock = 0")
        except:
            pass

        # 4. thumbnail -> thumb
        try:
            c.execute("UPDATE materials SET thumb = thumbnail WHERE thumbnail IS NOT NULL AND thumbnail != ''")
        except:
            pass

        # 5. note1 -> remark1
        try:
            c.execute("UPDATE materials SET remark1 = note1 WHERE note1 IS NOT NULL AND note1 != ''")
        except:
            pass

        print("[DB] materials 表迁移完成")

    # ----- 检查是否需要创建旧表的缺失列 -----
    c.execute("PRAGMA table_info(operation_logs)")
    log_cols = [row[1] for row in c.fetchall()]
    if 'material_uuid' not in log_cols:
        try:
            c.execute("ALTER TABLE operation_logs ADD COLUMN material_uuid TEXT DEFAULT NULL")
        except:
            pass

    # ----- 创建默认管理员账号 -----
    c.execute("SELECT id FROM users WHERE username='admin' LIMIT 1")
    if not c.fetchone():
        import bcrypt
        hashed = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        c.execute("INSERT INTO users (username, password, real_name, role_id) VALUES (?, ?, ?, ?)",
                  ('admin', hashed, '管理员', 1))
        print("[DB] 默认管理员账号已创建: admin / admin123")
    else:
        # 确保admin关联到管理员角色
        c.execute("UPDATE users SET role_id=1 WHERE username='admin' AND (role_id IS NULL OR role_id != 1)")


def decimal_to_str(value):
    """将 Decimal 转换为字符串，用于 JSON 序列化"""
    if isinstance(value, Decimal):
        return str(value)
    return value


if __name__ == '__main__':
    init_db()
