# 版本归档记录

## 项目：物料管理系统 V2.0

---

## V2.1 功能增强（2026-05-15）

### 【版本修改记录】

**日期**：2026-05-15
**版本**：V2.1
**修改模块**：个人信息 / 用户管理 / 角色权限
**修改内容**：完善头像上传、确认密码、自定义角色功能

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `routes/auth.py` | 修改 | 头像上传 API、角色权限 API 适配新数据库结构 |
| `database.py` | 修改 | 添加 avatar 字段迁移 |
| `templates/index.html` | 修改 | 头像上传 UI、确认密码输入、自定义角色标签 |
| `static/js/app.js` | 修改 | 头像裁切上传、新增用户验证、角色权限管理 |

---

### 修改内容

#### 1. 个人信息头像上传功能

**前端**：
- 头像区域添加相机图标，点击可选择图片
- 支持 Cropper.js 裁切（200x200 正方形）
- 上传后实时更新页面显示

**后端 API**：
```python
POST /api/me/avatar  # 上传头像（支持 JSON base64 或文件上传）
DELETE /api/me/avatar  # 删除头像
```

**数据库**：
- `users` 表新增 `avatar` 字段（存储文件名）

#### 2. 新增用户确认密码

**改动前**：
```html
<div class="form-group">
  <label class="form-label">密码<span class="required">*</span></label>
  <input id="newPassword" class="form-control" type="password" placeholder="密码">
</div>
<!-- 无确认密码 -->
```

**改动后**：
```html
<div class="form-group">
  <label class="form-label">密码<span class="required">*</span></label>
  <input id="newPassword" class="form-control" type="password" placeholder="密码">
</div>
<div class="form-group">
  <label class="form-label">确认密码<span class="required">*</span></label>
  <input id="newPasswordConfirm" class="form-control" type="password" placeholder="再次输入密码">
</div>
```

**验证逻辑**：
- 两次密码必须一致
- 密码至少 6 位
- 新增真实姓名字段

#### 3. 角色权限管理自定义角色

**API 修复**：
- 适配新的数据库结构（`role_id`, `perm_key`, `enabled`）
- 支持创建、编辑、删除自定义角色

**前端**：
- 标签页显示预置角色（管理员、库管、领料员、访客）
- "自定义角色"按钮点击后可输入新角色名称
- 保存时自动创建新角色

---

### 优化 / 注意事项

1. **头像处理**：使用 Pillow 库自动裁切为 200x200 像素
2. **密码安全**：前端验证两次密码一致，后端验证密码长度
3. **角色管理**：预置角色（1-4）不可删除，自定义角色可自由增删

---

### Git 提交信息

```
V2.1: 功能增强 - 头像上传、确认密码、自定义角色
- 新增: 个人信息头像上传功能（支持裁切）
- 新增: 新增用户确认密码验证
- 修复: 角色权限 API 适配新数据库结构
- 新增: 自定义角色创建功能
```

---

## V2.0 数据库迁移修复（2026-05-14）

### 【版本修改记录】

**日期**：2026-05-14
**版本**：V2.0
**修改模块**：数据库初始化
**修改内容**：修复 `role_permissions` 表旧结构迁移问题

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `database.py` | 修改 | 添加旧表结构自动检测与迁移逻辑 |

---

### 修改内容

#### 问题描述

系统启动时报错：`table role_permissions has no column named role_id`

#### 原因分析

代码定义了新的表结构（`role_id`, `perm_key`, `enabled`），但现有数据库使用的是旧结构（`role TEXT`, `permissions TEXT`）。

#### 解决方案

在 `database.py` 中添加迁移逻辑：

```python
# 检测旧表结构
if 'role' in columns and 'role_id' not in columns:
    # 读取旧数据
    c.execute("SELECT role, permissions FROM role_permissions")
    old_data = c.fetchall()
    
    # 创建新表
    c.execute('''CREATE TABLE role_permissions_new (...)''')
    
    # 迁移数据到新表
    for role_name, perms_json in old_data:
        role_id = role_name_to_id.get(role_name, 1)
        # 解析 JSON 权限并逐条插入
        ...
    
    # 删除旧表，重命名新表
    c.execute("DROP TABLE role_permissions")
    c.execute("ALTER TABLE role_permissions_new RENAME TO role_permissions")
```

#### 迁移结果

| 项目 | 状态 |
|------|------|
| 表结构 | `id, role_id, perm_key, enabled, created_at` |
| 数据迁移 | 完整保留 |
| 外键约束 | 正常 |

---

### 优化 / 注意事项

1. **自动迁移**：系统启动时自动检测并迁移旧表结构
2. **数据完整**：保留所有原有的权限配置数据
3. **向后兼容**：支持首次安装（直接创建新表）和升级安装（迁移旧表）

---

### Git 提交信息

```
V2.0: 数据库迁移修复
- 新增: role_permissions 表旧结构自动迁移逻辑
- 修复: 启动时表结构不匹配错误
```

---

## V1.9 菜单结构调整 - 符合设计手册 V3.2（2026-05-14）

### 【版本修改记录】

**日期**：2026-05-14
**版本**：V1.9
**修改模块**：前端菜单结构 / 个人信息
**修改内容**：按照设计手册 V3.2 规范调整菜单结构

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `templates/index.html` | 修改 | 左侧导航恢复个人信息菜单、恢复简洁顶部栏 |
| `static/js/app.js` | 修改 | 更新个人信息页面显示真实姓名 |
| `routes/auth.py` | 修改 | `/api/me` 返回真实姓名字段 |

---

### 修改内容

#### 1. 左侧导航恢复「个人信息」菜单项

根据设计手册 V3.2 第 4.1 节规范，左侧导航应包含：
- 首页
- 物料信息
- 操作日志
- **个人信息**（独立页面）
- 后台管理（仅管理员）
- 关于

**移除**：顶部用户下拉菜单

#### 2. 顶部导航恢复简洁模式

根据设计手册 V3.2 第 4.2 节规范：
- 顶部仅显示 Logo + 系统名称
- 顶部无下拉菜单
- 用户名 + 退出按钮显示在右侧

#### 3. 个人信息页面功能完善

- 显示登录账号（只读）
- **显示真实姓名**（只读）
- 显示所属角色（只读）
- 显示创建时间
- 修改密码功能
- 用户管理区域（仅管理员可见，移入此处）

#### 4. 后端 API 更新

`/api/me` 接口新增返回 `real_name` 字段

---

---

## V1.8 菜单重构 - 个人信息页面（2026-05-14）

### 【版本修改记录】

**日期**：2026-05-14
**版本**：V1.8
**修改模块**：前端菜单结构 / 用户管理
**修改内容**：新增个人信息页面，删除独立用户管理菜单，用户管理移入个人信息页

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `templates/index.html` | 修改 | 新增个人信息页面、顶部用户下拉菜单 |
| `static/js/app.js` | 修改 | 新增 profile 路由和页面逻辑 |
| `routes/auth.py` | 修改 | 新增 `/api/me/password` 修改密码接口 |

---

### 修改内容

#### 1. 新增个人信息页面 `#profile`

**页面功能**：
- 显示当前用户信息（用户名、角色、创建时间）
- 修改密码功能（需验证旧密码，新密码至少6位）
- 密码修改成功后自动退出重新登录

**页面结构**：
```html
<div class="page" id="page-profile">
  <!-- 用户信息头部 -->
  <!-- 修改密码表单 -->
  <!-- 用户管理区域（仅管理员可见） -->
</div>
```

#### 2. 顶部用户下拉菜单

**改动前**：
```html
<div class="user-info">
  <span id="topUsername"></span>
  <div class="avatar" id="topAvatar">U</div>
  <button onclick="doLogout()">退出</button>
</div>
```

**改动后**：
```html
<div class="dropdown" id="userDropdown">
  <div class="user-info-trigger" onclick="toggleDropdown('userDropdownMenu')">
    <span id="topUsername"></span>
    <div class="avatar" id="topAvatar">U</div>
    <span>▾</span>
  </div>
  <div class="dropdown-menu" id="userDropdownMenu">
    <a href="#profile">👤 个人信息</a>
    <button onclick="doLogout()">🚪 退出登录</button>
  </div>
</div>
```

#### 3. 删除侧边栏独立用户管理菜单

**改动前**：
```html
<nav>
  <a href="#home">🏠 首页</a>
  <a href="#materials">📋 物料信息</a>
  <a href="#logs">📝 操作日志</a>
  <a href="#users" id="usersNav">👥 用户管理</a>  <!-- 删除 -->
  <a href="#about">ℹ️ 关于</a>
  <a href="#admin" id="adminNav">⚙️ 后台管理</a>
</nav>
```

**改动后**：
```html
<nav>
  <a href="#home">🏠 首页</a>
  <a href="#materials">📋 物料信息</a>
  <a href="#logs">📝 操作日志</a>
  <a href="#about">ℹ️ 关于</a>
  <a href="#admin" id="adminNav">⚙️ 后台管理</a>
</nav>
```

#### 4. 用户管理移入个人信息页

- 仅管理员角色在个人信息页显示"用户管理"区域
- 保留新增用户、删除用户功能
- 用户列表表格移入 `#profileUserManage` 区域

#### 5. 后端 API 新增

```python
@auth_bp.route('/api/me/password', methods=['POST'])
def change_password():
    # 验证旧密码
    # 更新新密码
    # 返回成功/失败
```

---

### 优化 / 注意事项

1. **用户体验**：顶部下拉菜单更符合现代Web应用交互习惯
2. **权限隔离**：用户管理仅对管理员可见，普通用户只能修改自己的密码
3. **安全设计**：修改密码后自动退出，要求重新登录
4. **向后兼容**：保留所有原有用户管理API不变

---

---

## V1.7 Hash路由重构（2026-05-14）

### 【版本修改记录】

**日期**：2026-05-14
**版本**：V1.7
**修改模块**：前端路由系统
**修改内容**：将前端从 JavaScript 类切换路由 重构为 Hash 路由模式

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `static/js/app.js` | 重构 | 新增 Hash 路由系统 Router |
| `templates/index.html` | 修改 | 导航链接改为 Hash 路由格式 |

---

### 修改内容

#### 1. Hash 路由系统 `Router`

新增 `Router` 对象，提供完整的路由管理功能：

```javascript
const Router = {
  routes: { ... },           // 路由映射表
  params: {},                // 路由参数
  parse(hash) { ... },       // 解析路由
  navigate(route, params) { ... },  // 导航
  replace(route, params) { ... },   // 替换路由
  getCurrent() { ... },       // 获取当前路由
  init() { ... },            // 初始化监听
  handleRouteChange() { ... } // 路由变化处理
}
```

**支持的路由**：
- `#home` - 首页
- `#materials` - 物料列表
- `#material-detail?id=xxx` - 物料详情
- `#logs` - 操作日志
- `#users` - 用户管理
- `#about` - 关于
- `#admin` - 后台管理
- `#admin?tab=fields` - 后台管理（指定tab）

#### 2. 路由参数支持

```javascript
// 带参数导航
Router.navigate('material-detail', { id: 123 });

// URL 变为：#material-detail?id=123
```

#### 3. 导航链接更新

```html
<!-- 旧格式 -->
<a href="#" onclick="switchPage('home', this)">首页</a>

<!-- 新格式 -->
<a href="#home">首页</a>
```

#### 4. 路由守卫

- 未登录用户访问需认证页面自动重定向到登录
- 登录用户访问登录页自动重定向到首页

#### 5. 浏览器历史支持

- 使用 `window.location.hash` 管理路由
- 浏览器前进/后退按钮正常工作
- 页面刷新保持当前路由状态

---

### 优化 / 注意事项

1. **向后兼容**：保留 `switchPage()` 函数用于内部页面切换
2. **URL 可分享**：用户可以直接分享带 Hash 的 URL
3. **书签支持**：用户可以收藏特定页面
4. **SEO 友好**：Hash 路由不会触发服务器请求

---

### 升级优势

- ✅ 路由状态可持久化（刷新、分享、书签）
- ✅ 浏览器前进/后退正常
- ✅ 解耦页面切换逻辑
- ✅ 支持路由参数和嵌套路由
- ✅ 更好的开发体验

---

---

## V1.6 版本归档（2026-05-14）

### 【版本修改记录】

**日期**：2026-05-14
**版本**：V1.6
**归档类型**：项目归档 / 设计文档完善

---

### 修改模块 / 文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `templates/index.html` | 修改 | 品牌Logo上传添加图像规格推荐提示 |
| `DESIGN_MANUAL.md` | 新增 | 完整设计手册文档 |

---

### 修改内容

#### 1. 品牌Logo上传功能增强
- **位置**：`templates/index.html` 第223行附近
- **内容**：在品牌Logo上传区域添加了图像规格推荐提示框
- **提示信息**：
  - 推荐尺寸：宽度 180-240px，高度 50-80px
  - 支持格式：PNG、JPG、GIF（建议使用 PNG 透明背景）
  - 最大文件：2MB
- **样式**：蓝色提示框，与整体界面风格协调

#### 2. 设计手册文档
- **文件**：`DESIGN_MANUAL.md`
- **内容**：全面记录项目设计规范，包括：
  - 项目概述与技术架构
  - 数据库设计（ER图、表结构）
  - 功能模块说明
  - API接口文档
  - 前端结构与函数列表
  - 开发规范
  - 后续开发规划建议
  - 部署说明

---



### 架构核实结果

- **页面架构**：单页 SPA（非 Hash 路由）
- **路由方式**：纯 JavaScript 类切换（display 控制）
- **技术栈**：Flask + SQLite + 原生 JavaScript + Cropper.js

> 注：设计手册中之前描述的"Hash路由"已更正为实际实现方式

---

### 项目当前状态

| 项目 | 状态 |
|------|------|
| 功能完整性 | 基础功能完整 |
| 文档完善度 | 已建立设计手册 |
| 代码规范 | 待持续完善 |
| 测试覆盖 | 未覆盖 |

---

### 下一步开发建议

1. **短期**：密码加密存储、数据导入导出
2. **中期**：报表统计、操作审批流
3. **长期**：前后端分离、ORM重构

---

### Git 提交信息

```
V1.6: 品牌Logo上传增强 + 设计手册文档
- 新增: DESIGN_MANUAL.md 完整设计手册
- 修改: templates/index.html Logo上传添加规格提示
```

---

### 版本历史

| 版本 | 日期 | 说明 |
|------|------|------|
| V1.0 | - | 初始版本（基础功能） |
| V1.6 | 2026-05-14 | Logo上传增强 + 设计手册 |

---

*归档时间：2026-05-14 18:45*
