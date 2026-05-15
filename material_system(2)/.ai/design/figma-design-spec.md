# 物料管理系统 V2.0 - 设计规范文档

> **文档版本**: 1.1  
> **创建日期**: 2026-05-15  
> **更新日期**: 2026-05-15  
> **基于**: 物料管理系统前端代码反推  
> **技术栈**: 原生 CSS + JavaScript + Cropper.js  

---

## 一、基础设计系统

### 1.1 CSS 变量定义

```css
:root {
  /* 主色系 */
  --primary: #1677ff;      /* 主色调蓝 */
  --danger: #ff4d4f;       /* 危险/删除 */
  --success: #52c41a;      /* 成功/入库 */
  --warning: #faad14;      /* 警告/领料 */
  --info: #1677ff;         /* 信息/还料（同主色） */

  /* 背景与卡片 */
  --bg: #f5f7fa;           /* 页面背景 */
  --card: #fff;            /* 卡片背景 */

  /* 边框与文本 */
  --border: #e8e8e8;        /* 边框色 */
  --text: #333;             /* 主文本 */
  --muted: #999;            /* 次要文本 */
}
```

### 1.2 字体规范

| 元素 | 字体栈 | 字号 | 字重 |
|------|--------|------|------|
| 正文 | `-apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif` | 14px | normal |
| 标题 H2 | 同上 | 20px | bold |
| 卡片标题 | 同上 | 15px | 600 |
| 表头 | 同上 | 13px | 600 |
| 辅助文本 | 同上 | 12px | normal |
| 按钮 | 同上 | 13px | 500 |
| 小按钮 | 同上 | 12px | normal |

### 1.3 间距系统

| 名称 | 值 | 使用场景 |
|------|-----|----------|
| xs | 4px | 紧凑元素间距 |
| sm | 8px | 按钮间距、列表项间距 |
| md | 12px | 表单项内间距 |
| base | 16px | 表单项间距、卡片内边距 |
| lg | 20px | 卡片间距、内容区内边距 |
| xl | 24px | 页面主内边距 |

---

## 二、页面布局规范

### 2.1 整体布局

```
┌──────────────────────────────────────────────────────────────┐
│                        登录页 (LoginPage)                     │
│  ┌────────────────────────────────────────────────────────┐  │
│  │              渐变背景 (135deg #1677ff → #00b0ff)        │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │              登录卡片 (360px宽)                   │  │  │
│  │  │  ┌─────────────────────────────────────────┐   │  │  │
│  │  │  │           Logo 区域                      │   │  │  │
│  │  │  │           标题                          │   │  │  │
│  │  │  │           用户名输入                     │   │  │  │
│  │  │  │           密码输入                       │   │  │  │
│  │  │  │           登录按钮                       │   │  │  │
│  │  │  └─────────────────────────────────────────┘   │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│                        主界面 (AppLayout)                     │
│  ┌─────────┬──────────────────────────────────────────────┐  │
│  │         │                    顶栏 (Topbar)               │  │
│  │         │  ┌──────────────────┬──────────────────────┐ │  │
│  │ 侧边栏   │  │  面包屑导航       │  用户信息 + 退出     │ │  │
│  │         │  └──────────────────┴──────────────────────┘ │  │
│  │ 200px   ├──────────────────────────────────────────────┤  │
│  │ 固定宽度 │                                              │  │
│  │         │                   内容区 (Content)            │  │
│  │ Logo    │                                              │  │
│  │ 导航菜单 │  ┌────────────────────────────────────────┐ │  │
│  │ 版本号   │  │              页面卡片 (Card)              │ │  │
│  │         │  │                                        │ │  │
│  │         │  │  筛选栏 / 工具栏 / 表格 / 图块视图       │ │  │
│  │         │  │                                        │ │  │
│  │         │  │                                        │ │  │
│  │         │  └────────────────────────────────────────┘ │  │
│  │         │                                              │  │
│  └─────────┴──────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 登录页布局

| 参数 | 值 |
|------|-----|
| 容器 | `display: flex; align-items: center; justify-content: center; min-height: 100vh;` |
| 背景渐变 | `linear-gradient(135deg, #1677ff 0%, #00b0ff 100%)` |
| 卡片宽度 | 360px |
| 卡片内边距 | 40px |
| 卡片圆角 | 12px |
| 卡片阴影 | `0 8px 32px rgba(0,0,0,.15)` |
| Logo 高度 | max-height: 64px |
| Logo 宽度 | max-width: 200px |
| 标题字号 | 20px，字重 bold |
| 按钮高度 | 40px |
| 按钮字号 | 15px |
| 输入框间距 | 16px |

### 2.3 主界面布局

#### 侧边栏 (Sidebar)

| 参数 | 值 |
|------|-----|
| 宽度 | 200px（固定，不伸缩） |
| 背景色 | #001529 |
| Logo 区域高度 | 56px |
| Logo 内边距 | 14px 16px |
| Logo 字号 | 15px，字重 bold |
| Logo 文字颜色 | #fff |
| Logo 底部边框 | 1px solid #002140 |
| 导航项内边距 | 12px 20px |
| 导航文字颜色 | rgba(255,255,255,0.75) |
| 导航激活背景 | var(--primary) #1677ff |
| 版本号位置 | margin-top: auto |
| 版本号内边距 | 16px |
| 版本号颜色 | rgba(255,255,255,.4) |
| 版本号字号 | 12px |

#### 顶栏 (Topbar)

| 参数 | 值 |
|------|-----|
| 高度 | 56px |
| 背景色 | #fff |
| 内边距 | 0 24px |
| 底部边框 | 1px solid var(--border) |
| 阴影 | `0 1px 4px rgba(0,0,0,.08)` |
| 面包屑字号 | 13px |
| 面包屑颜色 | var(--muted) |
| 用户信息间距 | 12px |
| 用户名字号 | 13px |
| 用户名颜色 | #555 |

#### 内容区 (Content)

| 参数 | 值 |
|------|-----|
| 内边距 | 24px |
| overflow | overflow-y: auto |
| 页面默认显示 | display: none |
| 页面激活显示 | display: block |

---

## 三、页面组件规范

### 3.1 卡片 (Card)

| 参数 | 值 |
|------|-----|
| 背景色 | var(--card) #fff |
| 圆角 | 8px |
| 内边距 | 20px |
| 底部外边距 | 20px |
| 阴影 | `0 1px 4px rgba(0,0,0,.06)` |
| 标题字号 | 15px |
| 标题字重 | 600 |
| 标题下边距 | 16px |

### 3.2 统计卡片 (Stat Card)

| 参数 | 值 |
|------|-----|
| 容器布局 | `display: flex; gap: 16px; margin-bottom: 20px;` |
| 卡片布局 | `flex: 1; text-align: center;` |
| 数字字号 | 32px |
| 数字字重 | bold |
| 数字颜色 | var(--primary) |
| 标签颜色 | var(--muted) |
| 标签上边距 | 4px |
| 悬停效果 | transform: translateY(-2px) |
| 过渡动画 | 0.2s |
| 危险态数字色 | var(--danger) |

### 3.3 筛选栏 (Filter Bar)

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 8px; flex-wrap: wrap; align-items: flex-end;` |
| 下边距 | 16px |
| 输入框/选择器高度 | 34px |
| 输入框内边距 | 0 10px |
| 输入框边框 | 1px solid var(--border) |
| 输入框圆角 | 4px |
| 输入框字号 | 13px |
| 聚焦边框色 | var(--primary) |

### 3.4 工具栏 (Toolbar)

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 8px; justify-content: space-between; align-items: center;` |
| 下边距 | 12px |
| 排序选择器高度 | 32px |
| 排序选择器边框 | 1px solid #e8e8e8 |
| 排序选择器圆角 | 4px |
| 排序选择器内边距 | 0 8px |
| 排序选择器字号 | 13px |

### 3.5 视图切换 (View Toggle)

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 4px;` |
| 按钮尺寸 | 32px × 32px |
| 按钮边框 | 1px solid var(--border) |
| 按钮背景 | #fff |
| 按钮圆角 | 4px |
| 按钮字号 | 14px |
| 激活态背景 | var(--primary) |
| 激活态文字色 | #fff |
| 激活态边框色 | var(--primary) |

### 3.6 表格 (Table)

| 参数 | 值 |
|------|-----|
| 宽度 | 100% |
| 边框折叠 | collapse |
| 表头背景 | #fafafa |
| 表头字重 | 600 |
| 表头字号 | 13px |
| 单元格内边距 | 10px 12px |
| 单元格下边框 | 1px solid var(--border) |
| 行悬停背景 | #f5f7fa |

### 3.7 图块视图 (Grid View)

| 参数 | 值 |
|------|-----|
| 布局 | `display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px;` |
| 卡片内边距 | 16px |
| 卡片圆角 | 8px |
| 卡片阴影 | `0 1px 4px rgba(0,0,0,.06)` |
| 卡片悬停阴影 | `0 4px 12px rgba(0,0,0,.12)` |
| 缩略图宽度 | 100% |
| 缩略图高度 | 120px |
| 缩略图圆角 | 4px |
| 缩略图背景 | #fafafa |
| 名称字重 | 600 |
| 副标题字号 | 12px |
| 副标题颜色 | var(--muted) |
| 库存上边距 | 8px |
| 库存字号 | 13px |

### 3.8 分页 (Pagination)

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 4px; margin-top: 16px;` |
| 按钮尺寸 | 32px × 32px |
| 按钮边框 | 1px solid var(--border) |
| 按钮背景 | #fff |
| 按钮圆角 | 4px |
| 激活态背景 | var(--primary) |
| 激活态文字色 | #fff |
| 激活态边框色 | var(--primary) |
| 统计文字颜色 | #999 |
| 统计文字字号 | 13px |
| 统计右间距 | 8px |

### 3.9 下拉菜单 (Dropdown)

| 参数 | 值 |
|------|-----|
| 定位方式 | relative + absolute |
| 菜单位置 | right: 0; top: calc(100% + 4px) |
| 最小宽度 | 100px |
| 背景色 | #fff |
| 边框 | 1px solid var(--border) |
| 圆角 | 6px |
| 阴影 | `0 4px 16px rgba(0,0,0,.12)` |
| z-index | 500 |
| 菜单项内边距 | 8px 16px |
| 菜单项字号 | 13px |
| 菜单项悬停背景 | #f5f7fa |

---

## 四、按钮系统

### 4.1 按钮规格

| 类型 | 背景色 | 文字色 | 高度 | 内边距 | 字号 | 字重 | 圆角 |
|------|--------|--------|------|--------|------|------|------|
| primary | #007bff | #fff | 34px | 0 16px | 13px | 500 | 4px |
| default | #fff | var(--text) | 34px | 0 16px | 13px | 500 | 4px |
| danger | var(--danger) | #fff | 34px | 0 16px | 13px | 500 | 4px |
| success | #28a745 | #fff | 34px | 0 16px | 13px | 500 | 4px |
| warning | #ffc107 | #333 | 34px | 0 16px | 13px | 500 | 4px |
| info | #fd7e14 | #fff | 34px | 0 16px | 13px | 500 | 4px |
| sm | 同上 | 同上 | 28px | 0 10px | 12px | normal | 4px |

### 4.2 按钮状态

| 状态 | 效果 |
|------|------|
| default | opacity: 1 |
| hover | opacity: 0.85 |
| disabled | pointer-events: none (间接禁用) |
| loading | 无特定样式 |

### 4.3 按钮应用场景

| 场景 | 按钮类型 |
|------|----------|
| 新增物料/用户 | btn-primary |
| 编辑物料 | btn-primary btn-sm |
| 入库操作 | btn-success btn-sm |
| 领料操作 | btn-warning btn-sm |
| 还料操作 | btn-info btn-sm |
| 删除操作 | btn-danger btn-sm |
| 取消/重置 | btn-default |
| 批量操作 | 根据操作类型选择 |
| 保存提交 | btn-primary |

---

## 五、表单系统

### 5.1 输入框 (Input)

| 参数 | 值 |
|------|-----|
| 宽度 | 100% |
| 高度 | 34px |
| 内边距 | 0 10px |
| 边框 | 1px solid var(--border) |
| 圆角 | 4px |
| 字号 | 13px |
| 聚焦边框色 | var(--primary) |
| 聚焦轮廓 | outline: none |

### 5.2 文本域 (Textarea)

| 参数 | 值 |
|------|-----|
| 最小高度 | auto |
| 内边距 | 8px 10px |
| 调整方式 | resize: vertical |
| 其他同输入框 | - |

### 5.3 选择器 (Select)

| 参数 | 值 |
|------|-----|
| 高度 | 34px (标准) / 32px (筛选栏) |
| 内边距 | 0 10px (标准) / 0 8px (筛选栏) |
| 边框 | 1px solid var(--border) |
| 圆角 | 4px |
| 字号 | 13px |
| 聚焦边框色 | var(--primary) |

### 5.4 表单组 (Form Group)

| 参数 | 值 |
|------|-----|
| 下边距 | 16px |
| 标签字号 | 13px |
| 标签字重 | 500 |
| 标签下边距 | 6px |
| 必填标识色 | var(--danger) |
| 辅助说明字号 | 11px |
| 辅助说明颜色 | #999 |

### 5.5 表单行 (Form Row)

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 12px;` |
| 表单项 | flex: 1 |

### 5.6 数据列表 (Datalist)

| 参数 | 值 |
|------|-----|
| 定位方式 | absolute |
| 位置 | top: 100%; left: 0; right: 0; |
| 背景色 | #fff |
| 边框 | 1px solid var(--border) |
| 圆角 | 4px |
| 最大高度 | 160px |
| z-index | 10 |
| 阴影 | `0 4px 12px rgba(0,0,0,.1)` |
| 显示动画 | display: block |
| 列表项内边距 | 7px 12px |
| 列表项字号 | 13px |
| 列表项悬停背景 | #f5f7fa |

---

## 六、徽章系统 (Badge)

### 6.1 徽章规格

| 参数 | 值 |
|------|-----|
| 显示方式 | inline-block |
| 内边距 | 2px 8px |
| 圆角 | 10px (胶囊形) |
| 字号 | 11px |

### 6.2 徽章类型

| 类型 | 背景色 | 文字色 | 边框色 | 使用场景 |
|------|--------|--------|--------|----------|
| success | #e8f5e9 | #28a745 | #a5d6a7 | 充足库存 |
| warning | #fff8e1 | #d39e00 | #ffe082 | 低库存 |
| danger | #fff2f0 | var(--danger) | #ffccc7 | 缺货/删除 |
| info | #fff3e0 | #fd7e14 | #ffb74d | 还料操作 |
| primary | #e6f4ff | var(--primary) | #91caff | 自定义角色 |

---

## 七、弹窗系统 (Modal)

### 7.1 弹窗遮罩

| 参数 | 值 |
|------|-----|
| 定位方式 | fixed |
| 位置 | inset: 0 (全屏) |
| 背景色 | rgba(0,0,0,.5) |
| z-index | 1000 |
| 布局 | flex + center + middle |
| 显示方式 | display: flex (激活) / display: none (隐藏) |

### 7.2 弹窗主体

| 参数 | 值 |
|------|-----|
| 背景色 | #fff |
| 圆角 | 8px |
| 内边距 | 24px |
| 最小宽度 | 480px (标准) |
| 最大宽度 | 90vw |
| 最大高度 | 85vh |
| overflow | overflow-y: auto |

### 7.3 弹窗变体

| 弹窗类型 | 最小宽度 | 特殊样式 |
|----------|----------|----------|
| 新增物料 | 900px (实际1060px) | 左侧缩略图 + 右侧表单 |
| 批量编辑 | 500px | - |
| 批量库存 | 360px | - |
| 新增用户 | 360px | - |
| 自定义列 | 320px | - |
| 裁切弹窗 | 520px (实际640px) | 无内边距，自定义头部 |

### 7.4 弹窗头部

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; justify-content: space-between; align-items: center;` |
| 下边距 | 20px |
| 标题字号 | 16px |
| 标题字重 | 600 |
| 关闭按钮字号 | 20px |
| 关闭按钮颜色 | var(--muted) |
| 关闭按钮样式 | background: none; border: none; cursor: pointer; |

### 7.5 弹窗底部

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 8px; justify-content: flex-end;` |
| 上边框 | 1px solid var(--border) |
| 上内边距 | 16px |
| 上外边距 | 20px (标准) / 16px (物料表单) |

---

## 八、裁切弹窗 (Crop Modal)

### 8.1 裁切弹窗规格

| 参数 | 值 |
|------|-----|
| 最小宽度 | 520px |
| 最大宽度 | 640px |
| 内边距 | 0 (覆盖默认24px) |
| 圆角 | 8px |
| overflow | hidden |

### 8.2 裁切头部

| 参数 | 值 |
|------|-----|
| 内边距 | 16px 20px |
| 下边框 | 1px solid #e8e8e8 |
| 下外边距 | 0 (覆盖默认20px) |

### 8.3 裁切提示

| 参数 | 值 |
|------|-----|
| 上外边距 | 12px |
| 左右外边距 | 20px |
| 文字颜色 | #888 |
| 字号 | 13px |
| 文字对齐 | center |

### 8.4 裁切区域

| 参数 | 值 |
|------|-----|
| 上下外边距 | 16px |
| 左右外边距 | 20px |
| 背景色 | #1a1a1a |
| 圆角 | 8px |
| overflow | hidden |
| 视口高度 | 420px |

### 8.5 裁切底部

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; justify-content: space-between; align-items: center;` |
| 上下内边距 | 10px 20px 14px |
| 背景色 | #fafafa |
| 上边框 | 1px solid #e8e8e8 |
| 模式提示字号 | 12px |
| 模式提示颜色 | #999 |

### 8.6 Cropper.js 自定义样式

| 选择器 | 样式 |
|--------|------|
| .cropper-view-box | outline: 2px solid var(--primary); outline-offset: -2px; background: none |
| .cropper-face | background: none |
| .cropper-crop-box | border: none |
| .cropper-modal | background: rgba(0,0,0,.7) |
| .cropper-dashed | border-color: rgba(255,255,255,.5) |
| .cropper-line, .cropper-point | background-color: var(--primary) |
| .cropper-point | width/height: 10px; opacity: 1; border-radius: 50% |

---

## 九、Toast 提示

| 参数 | 值 |
|------|-----|
| 定位方式 | fixed |
| 位置 | top: 20px; right: 20px; |
| 内边距 | 12px 20px |
| 圆角 | 6px |
| 文字颜色 | #fff |
| 字号 | 14px |
| z-index | 9999 |
| 默认透明度 | opacity: 0 |
| 显示透明度 | opacity: 1 |
| 过渡动画 | opacity 0.3s |
| 交互方式 | pointer-events: none (不阻止点击) |
| 自动消失 | 2500ms |

### Toast 类型

| 类型 | 背景色 |
|------|--------|
| success | var(--success) #52c41a |
| error | var(--danger) #ff4d4f |
| info | var(--primary) #1677ff |

---

## 十、后台管理页面

### 10.1 后台管理选项卡

| 参数 | 值 |
|------|-----|
| 布局 | `display: flex; gap: 4px; flex-wrap: wrap;` |
| 下边距 | 16px |
| 选项按钮高度 | 36px |
| 选项按钮内边距 | 0 20px |
| 选项按钮边框 | 1px solid var(--border) |
| 选项按钮圆角 | 6px 6px 0 0 |
| 选项按钮背景 | #fff |
| 选项按钮字号 | 13px |
| 选项按钮颜色 | var(--muted) |
| 激活态背景 | var(--primary) |
| 激活态文字色 | #fff |
| 激活态边框色 | var(--primary) |
| 面板圆角 | 0 8px 8px 8px |

### 10.2 权限管理

| 参数 | 值 |
|------|-----|
| 角色标签布局 | `display: flex; gap: 4px; flex-wrap: wrap;` |
| 角色标签内边距 | 6px 16px |
| 角色标签边框 | 1px solid var(--border) |
| 角色标签圆角 | 4px |
| 角色标签字号 | 13px |
| 权限区块背景 | #fafafa |
| 权限区块圆角 | 8px |
| 权限区块内边距 | 12px 16px |
| 权限区块标题字号 | 13px |
| 权限区块标题字重 | 600 |
| 权限项内边距 | 4px 0 |
| 权限项标签字号 | 13px |
| 权限复选框尺寸 | 16px × 16px |

### 10.3 模板管理

| 参数 | 值 |
|------|-----|
| 类型标签高度 | 32px |
| 类型标签内边距 | 0 16px |
| 模板列表最小高度 | 200px |
| 模板列表最大高度 | 400px |
| 模板项内边距 | 10px 12px |
| 模板项背景 | #fafafa |
| 模板项边框 | 1px solid var(--border) |
| 模板项圆角 | 6px |
| 模板项下边距 | 8px |

### 10.4 默认缩略图

| 参数 | 值 |
|------|-----|
| 容器布局 | `display: flex; gap: 16px; flex-wrap: wrap;` |
| 缩略图框尺寸 | 140px × 140px |
| 缩略图框边框 | 2px dashed var(--border) |
| 缩略图框圆角 | 8px |
| 缩略图框背景 | #fafafa |
| 缩略图悬停边框色 | var(--primary) |
| 图片填充方式 | object-fit: cover |

### 10.5 Logo 管理

| 参数 | 值 |
|------|-----|
| 预览框宽度 | 300px |
| 预览框高度 | 140px |
| 预览框边框 | 2px dashed var(--border) |
| 预览框圆角 | 8px |
| 预览框背景 | #fafafa |
| 图片最大高度 | 120px |
| 图片最大宽度 | 260px |
| 图片圆角 | 6px |

---

## 十一、角色权限配置

### 11.1 预置角色

| 角色 | Key | ID | 颜色 |
|------|-----|-----|------|
| 管理员 | admin | 1 | badge-danger |
| 库管 | warehouse | 2 | badge-success |
| 领料员 | picker | 3 | badge-info |
| 访客 | guest | 4 | badge-warning |

### 11.2 自定义角色

| 参数 | 值 |
|------|-----|
| 标记 | ⭐ (星号) |
| 徽章类型 | badge-primary |
| 添加按钮文字 | + |
| 添加按钮标题 | 添加自定义角色 |

### 11.3 权限分类

| 分类 | 权限项 |
|------|--------|
| 物料列表权限 | 查看、复选框多选、批量操作、排序、自定义列、筛选 |
| 物料操作权限 | 新增、编辑、删除、入库、领料、还料 |
| 后台配置权限 | Logo、数据库字段、模板管理、默认缩略图、角色权限 |
| 其他权限 | 操作日志查看、用户管理 |

---

## 十二、交互状态规范

### 12.1 悬停状态

| 组件 | 悬停效果 |
|------|----------|
| 侧边栏导航项 | 背景变 var(--primary)，文字变 #fff |
| 按钮 | opacity: 0.85 |
| 统计卡片 | transform: translateY(-2px) |
| 表格行 | 背景变 #f5f7fa |
| 图块卡片 | 阴影加深 |
| 默认缩略图框 | 边框色变 var(--primary) |
| 下拉菜单项 | 背景变 #f5f7fa |
| 模板项 | 背景变 #f0f0f0 |

### 12.2 聚焦状态

| 组件 | 聚焦效果 |
|------|----------|
| 输入框 | 边框色变 var(--primary)，outline: none |
| 选择器 | 边框色变 var(--primary) |
| 视图切换按钮 | 背景变 var(--primary)，文字变 #fff |
| 选项卡按钮 | 背景变 var(--primary)，文字变 #fff |
| 角色标签 | 背景变 var(--primary)，文字变 #fff |

### 12.3 选中状态

| 组件 | 选中效果 |
|------|----------|
| 侧边栏导航 | class: active，背景 var(--primary) |
| 选项卡按钮 | class: active，背景 var(--primary) |
| 角色标签 | class: active，背景 var(--primary) |
| 视图切换按钮 | class: active，背景 var(--primary) |
| 表格复选框 | class: selected，背景 #e6f4ff |
| 分页按钮 | class: active，背景 var(--primary) |

### 12.4 禁用状态

| 组件 | 禁用效果 |
|------|----------|
| 按钮 | pointer-events: none (间接禁用) |
| 复选框 | disabled 属性 |

### 12.5 加载状态

| 组件 | 加载效果 |
|------|----------|
| 表格空数据 | "加载中..." / "暂无数据" |
| Toast | 自动 2500ms 后消失 |

---

## 十三、动画与过渡

| 过渡属性 | 时长 | 缓动函数 |
|----------|------|----------|
| 导航悬停 | 0.2s | 默认 |
| 按钮悬停 | 0.2s | 默认 |
| 统计卡片悬停 | 0.2s | 默认 |
| Toast 显示 | 0.3s | 默认 |
| 表格行悬停 | 无动画 | - |
| 图块卡片悬停 | 0.2s | 默认 |
| 角色标签切换 | 0.2s | 默认 |
| 选项卡切换 | 0.2s | 默认 |

---

## 十四、响应式断点

| 断点 | 宽度 | 布局行为 |
|------|------|----------|
| 移动端 | < 768px | 未适配，需优化 |
| 平板 | 768px - 1024px | 基本适配 |
| 桌面 | > 1024px | 完整适配 |

---

## 十五、图标规范

### 15.1 Emoji 图标使用

| 位置 | Emoji | 含义 |
|------|-------|------|
| 首页 | 🏠 | 首页 |
| 物料信息 | 📋 | 物料列表 |
| 操作日志 | 📝 | 日志 |
| 个人信息 | 👤 | 用户 |
| 后台管理 | ⚙️ | 设置 |
| 关于 | ℹ️ | 信息 |
| 物料管理 | 📦 | 物料/库存 |
| 用户管理 | 👥 | 用户列表 |
| 品牌 Logo | 🖼 | 图片 |
| 数据库字段 | 🗄 | 数据库 |
| 模板管理 | 📋 | 列表 |
| 默认缩略图 | 🖼 | 图片 |
| 角色权限 | 🔐 | 锁/安全 |
| 品牌 Logo | 📐 | 尺寸 |

### 15.2 占位图标

| 元素 | 内容 |
|------|------|
| 空缩略图 | 📦 |
| 空表格 | 📦 或 emoji |
| 物料图块空图标 | 40px emoji |

---

## 十六、第三方依赖

| 库 | 版本 | 用途 | CDN |
|-----|------|------|-----|
| Cropper.js | 1.6.2 | 图片裁切 | jsdelivr |

---

## 十七、CSS 选择器命名规范

| 命名模式 | 示例 | 用途 |
|----------|------|------|
| kebab-case | .login-card, .stat-card | 主要类名 |
| block-element | .modal-header, .form-group | 模块+元素 |
| btn-{variant} | .btn-primary, .btn-danger | 按钮变体 |
| badge-{type} | .badge-success, .badge-warning | 徽章类型 |
| page-{name} | #page-home, #page-materials | 页面容器 |
| admin-tab | .admin-tab, .admin-tab-panel | 后台管理 |
| perm-{name} | .perm-role-tab, .perm-content | 权限管理 |

---

## 十八、可访问性规范

### 18.1 键盘导航

| 按键 | 功能 |
|------|------|
| Enter | 登录、确认按钮 |
| Escape | 关闭弹窗、下拉菜单 |
| Tab | 在输入框间切换 |

### 18.2 ARIA 属性

| 属性 | 使用场景 |
|------|----------|
| placeholder | 输入框提示 |
| title | 工具栏按钮提示 |

---

*本文档由代码反推生成，基于 2026-05-15 物料管理系统 V2.0 版本*
