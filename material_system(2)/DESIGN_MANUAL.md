# 物料管理系统 V2.0 - 设计手册

> **文档版本**: V1.0  
> **创建日期**: 2026-05-14  
> **技术栈**: Python Flask + SQLite + 原生 JavaScript + Cropper.js  
> **默认账号**: admin / admin123

---

## 一、项目概述

### 1.1 项目背景
物料管理系统是一款面向制造业、仓储物流等场景的 Web 应用，用于管理物料信息、跟踪库存变动、记录操作日志。

### 1.2 核心功能
| 模块 | 功能描述 |
|------|----------|
| **物料管理** | 物料增删改查、自动生成条码/二维码、缩略图裁切、备注2附件 |
| **库存业务** | 入库/领料/还料、批量操作、库存不足自动拦截 |
| **操作日志** | 全程自动记录、永久保存、多条件查询 |
| **模板联想** | 分类/名称/规格自动记忆、智能补全 |
| **权限管理** | 四种角色（管理员/库管/领料员/访客）、细粒度权限控制 |
| **后台管理** | 品牌Logo上传、数据库字段扩展、模板管理、默认缩略图配置 |

### 1.3 项目结构
```
material_system(2)/
├── app.py                 # Flask 主入口（蓝图注册、启动配置）
├── config.py              # 配置文件（数据库路径、上传限制、密钥）
├── database.py            # 数据库初始化与操作类
├── requirements.txt       # Python 依赖
├── data/                  # 数据目录
│   └── material.db        # SQLite 数据库
├── uploads/               # 上传文件目录（Logo、缩略图）
├── routes/                # 路由模块
│   ├── auth.py           # 认证与后台管理路由
│   ├── materials.py      # 物料管理路由
│   └── stock.py          # 库存管理路由
├── static/
│   ├── css/style.css     # 样式表
│   └── js/app.js         # 前端核心逻辑
└── templates/
    └── index.html         # 单页应用主模板
```

---

## 二、技术架构

### 2.1 架构图
```
┌─────────────────────────────────────────────────────────┐
│                     Browser (SPA)                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 登录页   │  │ 物料管理  │  │ 后台管理  │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │             │             │                     │
│       └─────────────┴─────────────┘                     │
│                      │ API Fetch                         │
└──────────────────────┼──────────────────────────────────┘
                       │
┌──────────────────────┼──────────────────────────────────┐
│              Flask Backend (Port 5000)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ auth_bp  │  │materials_bp│ │ stock_bp  │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │             │             │                     │
│       └─────────────┴─────────────┘                     │
│                      │                                   │
│              ┌───────┴───────┐                          │
│              │  database.py  │                          │
│              └───────┬───────┘                          │
│                      │                                   │
│              ┌───────┴───────┐                          │
│              │ SQLite (.db)  │                          │
│              └───────────────┘                          │
└─────────────────────────────────────────────────────────┘
```

### 2.2 技术选型
| 层级 | 技术 | 说明 |
|------|------|------|
| 后端框架 | Flask | 轻量级 Python Web 框架 |
| 数据库 | SQLite | 零配置、文件级数据库 |
| 前端 | 原生 JavaScript | 无框架依赖，单文件 SPA |
| 图片裁切 | Cropper.js | 客户端图片裁切 |
| 条码生成 | python-barcode | 服务端生成条形码 |
| 二维码生成 | qrcode | 服务端生成二维码 |
| 图片处理 | PIL/Pillow | 服务端图片处理 |

---

## 三、数据库设计

### 3.1 ER 图
```
┌──────────┐     ┌──────────────┐     ┌────────────────┐
│  users   │     │  materials   │────▶│ note2_items    │
├──────────┤     ├──────────────┤     ├────────────────┤
│ id       │     │ id           │     │ id             │
│ username │     │ uuid         │     │ material_id    │
│ password │     │ material_code│     │ content        │
│ role     │     │ category     │     │ files          │
│ perms    │     │ category2    │     │ created_at     │
└────┬─────┘     │ name         │     └────────────────┘
     │           │ spec         │            ▲
     │           │ stock_qty    │            │
     │           │ unit_price   │     ┌──────┴──────┐
     │           │ thumbnail    │     │thumbnail_hist│
     │           │ barcode_path │     ├─────────────┤
     │           │ qrcode_path  │     │ id           │
     │           │ ...          │     │ material_id  │
     │           └──────┬───────┘     │ path         │
     │                  │              │ created_at  │
     │                  │              └──────────────┘
┌────┴─────┐     ┌──────┴───────┐
│role_perms│     │operation_logs│
├──────────┤     ├──────────────┤
│ id       │     │ id           │
│ role     │     │ material_id  │
│ perm_key │     │ operator      │
│ enabled  │     │ action        │
└──────────┘     │ detail        │
                 │ created_at    │
                 └──────────────┘

┌─────────────────┐     ┌────────────────────┐
│ default_thumbs  │     │     templates      │
├─────────────────┤     ├────────────────────┤
│ id              │     │ id                 │
│ category        │     │ type (cat/cat2/    │
│ thumb_path      │     │      name/spec)    │
│ created_at      │     │ value              │
└─────────────────┘     │ use_count          │
                        └────────────────────┘
```

### 3.2 表结构详解

#### users（用户表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| username | TEXT | 用户名（唯一） |
| password | TEXT | 密码（明文存储，待优化） |
| role | TEXT | 角色：admin/warehouse/picker/guest |
| created_at | TIMESTAMP | 创建时间 |

#### materials（物料主表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| uuid | TEXT | 唯一标识符 |
| material_code | TEXT | 物料编码 |
| category | TEXT | 分类 |
| category2 | TEXT | 二级分类 |
| name | TEXT | 物料名称 |
| spec | TEXT | 规格 |
| stock_qty | REAL | 库存数量 |
| unit_price | REAL | 单价 |
| freight | REAL | 运费 |
| location | TEXT | 存放位置 |
| thumbnail | TEXT | 缩略图路径 |
| barcode_path | TEXT | 条码图片路径 |
| qrcode_path | TEXT | 二维码图片路径 |
| channel | TEXT | 渠道 |
| purchase_chain | TEXT | 采购链路 |
| phone | TEXT | 联系电话 |
| purchase_links | TEXT | 采购链接（JSON数组） |
| note | TEXT | 备注1 |
| note2 | TEXT | 备注2（富文本） |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

> **动态字段**：系统支持通过后台管理向 materials 表添加自定义字段。

#### note2_items（备注2附件表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| material_id | INTEGER | 关联物料ID |
| content | TEXT | 附件描述 |
| files | TEXT | 附件文件路径（JSON数组） |
| created_at | TIMESTAMP | 创建时间 |

#### templates（模板联想表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| type | TEXT | 类型：category/category2/name/spec |
| value | TEXT | 模板值 |
| use_count | INTEGER | 使用次数（用于排序） |

#### operation_logs（操作日志表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| material_id | INTEGER | 关联物料ID（可为NULL） |
| material_uuid | TEXT | 物料UUID |
| operator | TEXT | 操作人 |
| action | TEXT | 操作类型：create/update/delete/in/out/return |
| detail | TEXT | 详细信息（JSON） |
| created_at | TIMESTAMP | 操作时间 |

#### default_thumbnails（默认缩略图配置表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| category | TEXT | 分类 |
| thumb_path | TEXT | 缩略图路径 |
| created_at | TIMESTAMP | 创建时间 |

#### role_permissions（角色权限配置表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| role | TEXT | 角色名 |
| perm_key | TEXT | 权限键 |
| enabled | INTEGER | 是否启用（1/0） |

---

## 四、功能模块说明

### 4.1 登录认证模块

**流程**：
```
用户输入账号密码 → POST /api/login → 验证用户名密码
→ 创建 session → 返回用户信息 → 前端跳转首页
```

**角色权限矩阵**：
| 权限项 | admin | warehouse | picker | guest |
|--------|-------|-----------|--------|-------|
| 登录系统 | ✓ | ✓ | ✓ | ✓ |
| 查看物料列表 | ✓ | ✓ | ✓ | ✓ |
| 新增物料 | ✓ | ✓ | ✗ | ✗ |
| 编辑物料 | ✓ | ✓ | ✗ | ✗ |
| 删除物料 | ✓ | ✗ | ✗ | ✗ |
| 入库操作 | ✓ | ✓ | ✗ | ✗ |
| 领料操作 | ✓ | ✓ | ✓ | ✗ |
| 还料操作 | ✓ | ✓ | ✓ | ✗ |
| 用户管理 | ✓ | ✗ | ✗ | ✗ |
| 后台管理 | ✓ | ✗ | ✗ | ✗ |
| 查看日志 | ✓ | ✓ | ✗ | ✗ |

### 4.2 物料管理模块

**列表视图**：
- 支持列表视图和图块视图切换
- 自定义列显示（拖拽排序、本地持久化）
- 多条件筛选：分类、名称、规格、操作人、时间范围
- 模糊搜索

**新增/编辑流程**：
```
填写表单 → 选择分类 → 自动联想分类2
→ 填写名称 → 自动联想规格
→ 上传缩略图 → Cropper.js 裁切
→ 自动生成条码/二维码
→ 保存 → 记录操作日志
```

**模板联想机制**：
- 用户输入时，实时从 templates 表查询匹配项
- 按 use_count 降序排列，返回前10条
- 选择后 use_count +1

### 4.3 库存管理模块

**入库流程**：
```
选择物料 → 输入入库数量 → 选择操作人
→ 确认 → stock_qty += 数量 → 记录日志
```

**领料流程**：
```
选择物料 → 输入领料数量 → 选择操作人
→ 检查 stock_qty >= 领料数量
  → 不足：提示并阻止
  → 充足：stock_qty -= 数量 → 记录日志
```

**还料流程**：
```
选择物料 → 输入还料数量 → 选择操作人
→ stock_qty += 数量 → 记录日志
```

### 4.4 后台管理模块

**品牌Logo上传**：
- 推荐尺寸：180-240px × 50-80px
- 支持格式：PNG、JPG、GIF
- 最大文件：2MB
- 上传后替换侧边栏和登录页Logo

**数据库字段管理**：
- 向 materials 表添加自定义字段
- 支持类型：TEXT、INTEGER、REAL
- 可设置默认值

**模板管理**：
- 查看/编辑/删除模板联想项
- 按类型分组展示

**默认缩略图**：
- 为每个分类设置默认缩略图
- 新增物料时自动应用

**角色权限管理**：
- 独立设置每个角色的权限开关
- 实时生效

---

## 五、API 接口文档

### 5.1 认证模块 (auth_bp)

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/login | 登录 | 公开 |
| POST | /api/logout | 登出 | 登录 |
| GET | /api/me | 获取当前用户信息 | 登录 |

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/users | 用户列表 | admin |
| POST | /api/users | 新增用户 | admin |
| PUT | /api/users/<id> | 更新用户 | admin |
| DELETE | /api/users/<id> | 删除用户 | admin |

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/admin/logo | 获取Logo状态 | admin |
| POST | /api/admin/logo | 上传Logo | admin |
| GET | /api/admin/fields | 获取字段列表 | admin |
| POST | /api/admin/fields | 添加字段 | admin |
| DELETE | /api/admin/fields/<id> | 删除字段 | admin |
| GET | /api/admin/default-thumbnails | 默认缩略图列表 | admin |
| POST | /api/admin/default-thumbnails | 设置默认缩略图 | admin |
| GET | /api/admin/permissions | 权限列表 | admin |
| PUT | /api/admin/permissions | 更新权限 | admin |

### 5.2 物料模块 (materials_bp)

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/materials | 物料列表（支持分页、筛选） | 登录 |
| POST | /api/materials | 新增物料 | warehouse+ |
| GET | /api/materials/<id> | 获取物料详情 | 登录 |
| PUT | /api/materials/<id> | 更新物料 | warehouse+ |
| DELETE | /api/materials/<id> | 删除物料 | admin |

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/materials/batch | 批量操作 | warehouse+ |
| POST | /api/materials/<id>/thumbnail | 上传缩略图 | warehouse+ |
| GET | /api/materials/<id>/thumbnail-history | 缩略图历史 | 登录 |

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/templates/<type> | 获取模板联想 | 登录 |
| GET | /api/note2/<material_id> | 获取备注2 | 登录 |
| POST | /api/note2/<material_id> | 保存备注2 | warehouse+ |

### 5.3 库存模块 (stock_bp)

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/stock/in | 入库 | warehouse+ |
| POST | /api/stock/out | 领料 | picker+ |
| POST | /api/stock/return | 还料 | picker+ |
| POST | /api/stock/batch-in | 批量入库 | warehouse+ |
| POST | /api/stock/batch-out | 批量领料 | picker+ |
| POST | /api/stock/batch-return | 批量还料 | picker+ |

| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/logs | 操作日志 | warehouse+ |
| GET | /api/stats | 统计数据 | 登录 |

---

## 六、前端结构

### 6.1 页面路由（Hash 模式）
| Hash | 页面ID | 说明 |
|------|--------|------|
| #login | #loginPage | 登录页 |
| #home | #page-home | 首页 |
| #materials | #page-materials | 物料列表 |
| #logs | #page-logs | 操作日志 |
| #users | #page-users | 用户管理 |
| #admin | #page-admin | 后台管理 |
| #about | #page-about | 关于页面 |

### 6.2 核心函数列表

**认证模块**：
- `checkLogin()` - 检查登录状态
- `doLogin()` - 执行登录
- `doLogout()` - 执行登出
- `requireAdmin()` - 管理员权限验证

**物料模块**：
- `loadMaterials()` - 加载物料列表
- `searchMaterials()` - 搜索物料
- `renderMaterials()` - 渲染物料列表
- `openAddModal()` - 打开新增弹窗
- `openEditModal(id)` - 打开编辑弹窗
- `saveMaterial()` - 保存物料
- `deleteMaterial(id)` - 删除物料

**模板联想**：
- `loadSuggest(type, input)` - 加载联想建议
- `handleSuggestSelect(type, value)` - 处理联想选择

**库存模块**：
- `openStockModal(type, id)` - 打开库存操作弹窗
- `doStockIn()` - 执行入库
- `doStockOut()` - 执行领料
- `doStockReturn()` - 执行还料

**批量操作**：
- `openBatchEditModal()` - 批量编辑
- `openBatchStockModal(type)` - 批量库存操作
- `doBatchEdit()` - 执行批量编辑
- `doBatchDelete()` - 执行批量删除

**缩略图模块**：
- `initCropper()` - 初始化裁切器
- `cropAndUpload()` - 裁切并上传
- `loadThumbnailHistory(id)` - 加载缩略图历史

**后台管理**：
- `loadAdminLogo()` - 加载Logo
- `uploadLogo()` - 上传Logo
- `loadAdminFields()` - 加载字段列表
- `addDbField()` - 添加字段
- `loadDefaultThumbnails()` - 加载默认缩略图
- `loadPermissions()` - 加载权限配置
- `savePermissions()` - 保存权限配置

---

## 七、开发规范

### 7.1 版本修改记录规范

**所有修改必须记录版本，统一格式：**

```markdown
【版本修改记录】
日期：YYYY-MM-DD
修改模块 / 文件：
修改内容：
修改需求：
优化 / 注意事项：
```

**Git 使用流程**：
1. 修改代码 → `git add .` → `git commit -m "【版本修改记录】..."`
2. 定期推送 → `git push`
3. 保持清晰的版本历史

### 7.2 API 规范
- 使用 RESTful 风格
- 返回格式统一：`{success: true/false, data: ..., message: ...}`
- 错误码使用 HTTP 状态码

### 7.3 前端规范
- 使用原生 JavaScript（ES6+）
- CSS 类名使用小写字母和连字符
- 函数命名使用驼峰命名
- 关键操作记录操作日志

### 7.4 数据库规范
- 主键统一使用 `id INTEGER PRIMARY KEY AUTOINCREMENT`
- 时间字段统一使用 `TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- 外键关联使用 `material_id` 命名

---

## 八、后续开发规划建议

### 8.1 短期优化（高优先级）
1. **密码加密存储** - 当前密码明文存储，存在安全隐患
2. **数据导出功能** - 支持导出 Excel/CSV
3. **数据导入功能** - 支持批量导入物料
4. **低库存预警** - 设置库存阈值，自动提醒

### 8.2 中期功能（中优先级）
1. **多语言支持** - i18n 国际化
2. **数据备份** - 自动备份数据库
3. **操作审批流** - 关键操作需要审批
4. **报表统计** - 库存报表、进出库统计图表

### 8.3 长期规划（低优先级）
1. **多租户支持** - 支持多企业使用
2. **移动端适配** - 响应式设计或小程序
3. **API 开放** - 提供 RESTful API 给第三方
4. **数据库迁移** - 支持 MySQL/PostgreSQL

### 8.4 技术债务
1. 重构为前后端分离架构（Vue/React + Flask API）
2. 引入 ORM 框架（SQLAlchemy）
3. 添加单元测试和集成测试
4. 优化图片存储策略（CDN/OSS）

---

## 九、部署说明

### 9.1 环境要求
- Python 3.8+
- pip 包管理器

### 9.2 安装步骤
```bash
# 1. 进入项目目录
cd material_system(2)

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务
python app.py
```

### 9.3 访问地址
- 本地访问：http://localhost:5000
- 默认账号：admin / admin123

---

## 附录

### A. 依赖清单
```
Flask>=2.0
python-barcode
qrcode[pil]
Pillow
Werkzeug
```

### B. 浏览器兼容性
- Chrome 80+
- Firefox 75+
- Edge 80+
- Safari 13+

### C. 联系方式
- 开发者：系统管理员
- 版本：V2.0

---

*本文档由 AI 辅助生成，基于 2026-05-14 项目状态*
