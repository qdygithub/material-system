// ============ Hash 路由系统 ============
const Router = {
  // 路由映射表
  routes: {
    '': 'home',
    'home': 'home',
    'materials': 'materials',
    'material-detail': 'material-detail',
    'logs': 'logs',
    'profile': 'profile',
    'about': 'about',
    'admin': 'admin',
    'admin-logo': 'admin',
    'admin-fields': 'admin',
    'admin-templates': 'admin',
    'admin-thumbnails': 'admin',
    'admin-permissions': 'admin'
  },
  
  // 路由参数
  params: {},
  
  // 解析路由
  parse(hash) {
    // 移除开头的 #
    const path = hash.replace(/^#\/?/, '');
    if (!path) return { route: 'home', params: {} };
    
    // 解析参数 (format: route?key=value&key2=value2)
    const [routePart, queryString] = path.split('?');
    const params = {};
    
    if (queryString) {
      queryString.split('&').forEach(pair => {
        const [key, value] = pair.split('=');
        if (key) params[decodeURIComponent(key)] = decodeURIComponent(value || '');
      });
    }
    
    return { route: routePart || 'home', params };
  },
  
  // 导航到指定路由
  navigate(route, params = {}) {
    let hash = '#' + route;
    if (Object.keys(params).length > 0) {
      const queryString = Object.entries(params)
        .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
        .join('&');
      hash += '?' + queryString;
    }
    window.location.hash = hash;
  },
  
  // 替换当前路由（不添加历史记录）
  replace(route, params = {}) {
    let hash = '#' + route;
    if (Object.keys(params).length > 0) {
      const queryString = Object.entries(params)
        .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
        .join('&');
      hash += '?' + queryString;
    }
    const current = window.location.href.split('#')[0];
    window.location.replace(current + hash);
  },
  
  // 获取当前路由
  getCurrent() {
    return this.parse(window.location.hash);
  },
  
  // 初始化路由监听
  init() {
    // 监听 hashchange 事件
    window.addEventListener('hashchange', () => this.handleRouteChange());
    
    // 初始路由处理
    this.handleRouteChange();
  },
  
  // 处理路由变化
  handleRouteChange() {
    const { route, params } = this.parse(window.location.hash);
    this.params = params;
    
    // 路由守卫：检查登录状态
    const publicRoutes = ['login', ''];
    if (!currentUser && !publicRoutes.includes(route)) {
      // 未登录且不是公开路由，重定向到登录
      this.replace('login');
      return;
    }
    
    // 执行路由对应的页面切换
    switch (route) {
      case 'home':
        switchPage('home');
        break;
      case 'materials':
        switchPage('materials');
        break;
      case 'material-detail':
        if (params.id) {
          openMaterialDetailModal(parseInt(params.id));
        } else {
          this.navigate('materials');
        }
        break;
      case 'logs':
        switchPage('logs');
        break;
      case 'profile':
        switchPage('profile');
        break;
      case 'about':
        switchPage('about');
        break;
      case 'admin':
        switchPage('admin');
        // 如果有子路由，切换到对应tab
        if (params.tab) {
          const tabMap = {
            'logo': 'logo',
            'fields': 'fields',
            'templates': 'templates',
            'thumbnails': 'thumbnails',
            'permissions': 'permissions'
          };
          const tabEl = document.querySelector(`[data-admin-tab="${tabMap[params.tab] || 'logo'}"]`);
          if (tabEl) {
            // 延迟执行确保DOM已渲染
            setTimeout(() => {
              tabEl.click();
            }, 50);
          }
        }
        break;
      case 'login':
        if (currentUser) {
          this.replace('home');
        }
        break;
      default:
        // 未知路由，跳转到首页
        this.replace('home');
    }
  }
};

// ============ 全局状态 ============
let currentUser = null;
let currentView = 'list';
let currentMaterialId = null;
let stockOperation = null;
let allMaterials = [];
let currentPage = 1;
const PAGE_SIZE = 20;
let note2MaterialId = null;
let debounceTimer = null;
let adminVerified = false;
let selectedIds = new Set();
let columnConfig = null;
let templateCategories = {};  // 存储分类数据用于联动
let cropperInstance = null;   // 裁切器实例
let cropTargetType = 'material';  // 裁切目标类型：material=物料缩略图，defaultThumb=默认缩略图

// 默认列配置 - V3.4 字段名称
const DEFAULT_COLUMNS = [
  { key: 'uuid_code', label: '唯一码', show: true, order: 0 },
  { key: 'material_code', label: '物料编码', show: true, order: 1 },
  { key: 'thumb', label: '缩略图', show: true, order: 2 },
  { key: 'name', label: '物料名称', show: true, order: 3 },
  { key: 'spec', label: '规格型号', show: true, order: 4 },
  { key: 'category', label: '一级分类', show: true, order: 5 },
  { key: 'sub_category', label: '二级分类', show: true, order: 6 },
  { key: 'item_name', label: '分类细项', show: true, order: 7 },
  { key: 'stock', label: '库存', show: true, order: 8 },
  { key: 'unit', label: '单位', show: true, order: 9 },
  { key: 'unit_price', label: '单价', show: true, order: 10 },
  { key: 'freight', label: '运费', show: true, order: 11 },
  { key: 'location', label: '库位', show: true, order: 12 },
  { key: 'remark1', label: '备注', show: true, order: 13 },
  { key: 'channel', label: '采购渠道', show: true, order: 14 },
  { key: 'phone', label: '供应商电话', show: true, order: 15 },
  { key: 'actions', label: '操作', show: true, order: 16, fixed: true }
];

// ============ 工具函数 ============
function toast(msg, type='success') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className = `toast ${type} show`;
  setTimeout(() => el.className = 'toast', 2500);
}

let confirmCallback = null;
function openConfirmModal(title, text, callback) {
  confirmCallback = callback;
  document.getElementById('confirmModalTitle').textContent = title;
  document.getElementById('confirmModalText').textContent = text;
  openModal('confirmModal');
}
function closeConfirmModal(confirmed) {
  closeModal('confirmModal');
  if (confirmCallback) {
    confirmCallback(confirmed);
    confirmCallback = null;
  }
}

function api(url, opts={}) {
  return fetch(url, {
    headers: {'Content-Type':'application/json'},
    credentials: 'same-origin',
    ...opts,
    body: opts.body ? (typeof opts.body==='string' ? opts.body : JSON.stringify(opts.body)) : undefined
  }).then(async r => {
    const text = await r.text();
    try {
      return JSON.parse(text);
    } catch (e) {
      // 非JSON响应（如401/500错误页面）
      if (!r.ok) {
        return { error: `请求失败 (${r.status})` };
      }
      return { error: '无效的响应格式' };
    }
  }).catch(err => {
    return { error: '网络请求失败: ' + err.message };
  });
}

function closeModal(id) {
  document.getElementById(id).classList.remove('show');
}

function openModal(id) {
  document.getElementById(id).classList.add('show');
}

function debounceSearch() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(searchMaterials, 400);
}

// ============ 页面切换（兼容 Hash 路由） ============
function switchPage(page, el) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.sidebar nav a').forEach(a => a.classList.remove('active'));
  
  const pageId = 'page-' + page;
  const pageEl = document.getElementById(pageId);
  if (pageEl) pageEl.classList.add('active');
  
  const breadcrumbs = {
    'home': '首页', 
    'materials': '物料信息', 
    'logs': '操作日志', 
    'profile': '个人信息',
    'about': '关于', 
    'admin': '后台管理'
  };
  document.getElementById('breadcrumb').textContent = breadcrumbs[page] || page;
  
  if (el) el.classList.add('active');
  
  // 页面初始化逻辑
  if (page === 'home') loadHome();
  if (page === 'materials') {
    initColumnConfig();
    searchMaterials();
  }
  if (page === 'logs') searchLogs();
  if (page === 'profile') loadProfile();
  if (page === 'admin') initAdminPage();
  
  closeAllDropdowns();
  return false;
}

// ============ 列配置管理 ============
function initColumnConfig() {
  const saved = localStorage.getItem('material_columns');
  if (saved) {
    try {
      columnConfig = JSON.parse(saved);
    } catch(e) {
      columnConfig = DEFAULT_COLUMNS.map(c => ({...c}));
    }
  } else {
    columnConfig = DEFAULT_COLUMNS.map(c => ({...c}));
  }
  updateColumnPanel();
}

function saveColumnConfig() {
  localStorage.setItem('material_columns', JSON.stringify(columnConfig));
}

function resetColumnConfig() {
  columnConfig = DEFAULT_COLUMNS.map(c => ({...c}));
  saveColumnConfig();
  updateColumnPanel();
  renderMaterials();
  closeModal('columnModal');
}

function updateColumnPanel() {
  const list = document.getElementById('columnList');
  const sorted = [...columnConfig].filter(c => !c.fixed).sort((a, b) => a.order - b.order);
  list.innerHTML = sorted.map(c => `
    <li class="column-item ${c.show ? 'active' : ''}" data-key="${c.key}" draggable="true">
      <span class="drag-handle">⋮⋮</span>
      <label><input type="checkbox" ${c.show ? 'checked' : ''} onchange="toggleColumn('${c.key}', this.checked)"> ${c.label}</label>
    </li>
  `).join('');
  initDragDrop();
}

function toggleColumn(key, show) {
  const col = columnConfig.find(c => c.key === key);
  if (col) col.show = show;
  saveColumnConfig();
  renderMaterials();
}

function confirmColumns() {
  saveColumnConfig();
  renderMaterials();
  closeModal('columnModal');
}

function initDragDrop() {
  const list = document.getElementById('columnList');
  let dragged = null;
  list.querySelectorAll('.column-item').forEach(item => {
    item.addEventListener('dragstart', e => {
      dragged = item;
      item.style.opacity = '0.5';
    });
    item.addEventListener('dragend', e => {
      item.style.opacity = '1';
      dragged = null;
    });
    item.addEventListener('dragover', e => e.preventDefault());
    item.addEventListener('drop', e => {
      e.preventDefault();
      if (dragged && dragged !== item) {
        const items = [...list.querySelectorAll('.column-item')];
        const fromIdx = items.indexOf(dragged);
        const toIdx = items.indexOf(item);
        const sorted = [...columnConfig].filter(c => !c.fixed).sort((a, b) => a.order - b.order);
        const [moved] = sorted.splice(fromIdx, 1);
        sorted.splice(toIdx, 0, moved);
        sorted.forEach((c, i) => {
          const col = columnConfig.find(x => x.key === c.key);
          if (col) col.order = i;
        });
        updateColumnPanel();
        saveColumnConfig();
      }
    });
  });
}

function openColumnModal() {
  if (!currentUser || currentUser.role === 'guest') {
    toast('访客无权配置列显示', 'error');
    return;
  }
  updateColumnPanel();
  openModal('columnModal');
}

// ============ 下拉菜单 ============
function toggleDropdown(id) {
  const el = document.getElementById(id);
  const isOpen = el.classList.contains('show');
  closeAllDropdowns();
  if (!isOpen) el.classList.add('show');
}

function closeAllDropdowns() {
  document.querySelectorAll('.dropdown-menu.show').forEach(d => d.classList.remove('show'));
}

document.addEventListener('click', function(e) {
  if (!e.target.closest('.dropdown')) closeAllDropdowns();
});

// ============ 登录 ============
async function checkLogin() {
  const res = await api('/api/me');
  if (res.logged_in) {
    currentUser = res;
    document.getElementById('loginPage').style.display = 'none';
    document.getElementById('appLayout').style.display = 'flex';
    document.getElementById('topUsername').textContent = res.username;
    // 顶部头像：支持自定义头像
    const topAvatar = document.getElementById('topAvatar');
    if (res.avatar) {
      topAvatar.innerHTML = `<img src="${res.avatar}" style="width:32px;height:32px;border-radius:50%;object-fit:cover;">`;
    } else {
      topAvatar.textContent = res.username[0].toUpperCase();
    }
    initRoleNav(res.role);
    loadBrandLogo();
    // 初始化路由系统
    Router.init();
  } else {
    currentUser = null;
    document.getElementById('loginPage').style.display = 'flex';
    document.getElementById('appLayout').style.display = 'none';
    loadLoginLogo();
    // 未登录时重定向到登录页
    Router.navigate('home');
  }
}

function initRoleNav(role) {
  // V3.4: 使用权限系统控制菜单显示
  const permissions = currentUser?.permissions || [];
  const isAdmin = permissions.includes('admin_config');
  document.getElementById('adminNav').style.display = isAdmin ? 'block' : 'none';
}

async function loadBrandLogo() {
  try {
    const res = await api('/api/admin/logo');
    if (res.has_logo) {
      document.getElementById('logoImgWrap').innerHTML = `<img src="${res.logo_url}?t=${Date.now()}" alt="logo">`;
      document.getElementById('logoText').style.display = 'none';
    }
  } catch(e) {}
}

async function loadLoginLogo() {
  const exts = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'];
  for (const ext of exts) {
    const url = `/uploads/brand_logo${ext}`;
    const ok = await fetch(url, {method:'HEAD'}).then(r=>r.ok).catch(()=>false);
    if (ok) {
      document.getElementById('loginLogoWrap').innerHTML = `<img src="${url}?t=${Date.now()}" alt="logo">`;
      break;
    }
  }
}

async function doLogin() {
  const res = await api('/api/login', {method:'POST', body:{
    username: document.getElementById('loginUser').value,
    password: document.getElementById('loginPass').value
  }});
  if (res.success) { 
    await checkLogin(); 
    // 登录成功后跳转到首页
    Router.navigate('home');
  }
  else toast(res.error || '登录失败', 'error');
}

async function doLogout() {
  await api('/api/logout', {method:'POST'});
  adminVerified = false;
  selectedIds.clear();
  currentUser = null;
  // 清除路由状态
  window.location.hash = '';
  checkLogin();
}

// ============ 首页 ============
async function loadHome() {
  const stats = await api('/api/stats');
  document.getElementById('statTotal').textContent = stats.total_materials;
  document.getElementById('statLow').textContent = stats.low_stock_count;
  const tbody = document.getElementById('recentLogs');
  if (!stats.recent_logs.length) {
    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#999;padding:20px;">暂无操作记录</td></tr>';
    return;
  }
  tbody.innerHTML = stats.recent_logs.map(l => `
    <tr>
      <td>${l.operated_at}</td>
      <td><span class="badge ${l.operation_type==='入库'?'badge-success':l.operation_type==='领料'?'badge-danger':l.operation_type==='还料'?'badge-info':'badge-warning'}">${l.operation_type}</span></td>
      <td>${l.material_name}</td>
      <td>${l.quantity}</td>
      <td>${l.stock_before}</td>
      <td>${l.stock_after}</td>
      <td>${l.operator}</td>
    </tr>`).join('');
}

function filterLowStock() {
  Router.navigate('materials', { filter: 'lowstock' });
  setTimeout(() => searchMaterials(), 100);
}

// ============ 物料列表 - V3.4 字段名称 ============
function getFilters(lowStockOnly=false) {
  const p = {
    material_code: document.getElementById('fUuid').value, // 原 uuid 改为 material_code
    category: document.getElementById('fCategory').value,
    sub_category: document.getElementById('fCategory2').value, // category2 -> sub_category
    item_name: document.getElementById('fCategoryItem').value, // category_item -> item_name
    name: document.getElementById('fName').value,
    spec: document.getElementById('fSpec').value,
    location: document.getElementById('fLocation').value,
    channel: document.getElementById('fChannel').value,
    sort: document.getElementById('sortSelect').value
  };
  const qs = Object.entries(p).filter(([,v])=>v).map(([k,v])=>`${k}=${encodeURIComponent(v)}`).join('&');
  return qs;
}

// V3.4: 物料列表 - stock_qty 改为 stock
async function searchMaterials(lowStockOnly=false) {
  // 检查是否有低库存筛选参数
  const { params } = Router.getCurrent();
  if (params.filter === 'lowstock') {
    lowStockOnly = true;
  }
  
  const qs = getFilters();
  const data = await api('/api/materials?' + qs);
  // V3.4: 字段改为 stock (NUMERIC)
  allMaterials = lowStockOnly ? data.filter(m => m.stock <= 5) : data;
  currentPage = 1;
  selectedIds.clear();
  renderMaterials();
}

function renderMaterials() {
  const start = (currentPage-1)*PAGE_SIZE;
  const page = allMaterials.slice(start, start+PAGE_SIZE);
  if (currentView === 'list') renderListView(page);
  else renderGridView(page);
  renderPagination();
  updateBatchBtns();
}

function getVisibleColumns() {
  if (!columnConfig) initColumnConfig();
  return [...columnConfig].filter(c => c.show).sort((a, b) => a.order - b.order);
}

function canEdit() {
  // V3.4: 使用权限系统
  const perms = currentUser?.permissions || [];
  return perms.includes('material_edit') || perms.includes('admin_config');
}

function canDelete() {
  const perms = currentUser?.permissions || [];
  return perms.includes('material_delete') || perms.includes('admin_config');
}

function canBatch() {
  const perms = currentUser?.permissions || [];
  return perms.includes('batch_operate') || perms.includes('admin_config');
}

function canCustomizeColumns() {
  const perms = currentUser?.permissions || [];
  return perms.includes('material_view') || perms.includes('admin_config');
}

function renderListView(mats) {
  const tbody = document.getElementById('materialTbody');
  if (!mats.length) {
    const cols = getVisibleColumns();
    tbody.innerHTML = `<tr><td colspan="${cols.length + 1}" style="text-align:center;color:#999;padding:40px;">暂无物料数据</td></tr>`;
    return;
  }
  const cols = getVisibleColumns();
  const isGuest = currentUser && currentUser.role === 'guest';
  
  // 表头
  const theadHtml = `<th style="width:36px;"><input type="checkbox" id="checkAll" onchange="toggleCheckAll(this)"></th>` + 
    cols.map(c => {
    if (c.key === 'seq') return `<th style="width:50px;">序号</th>`;
    if (c.key === 'thumb') return `<th style="width:52px;">缩略图</th>`;
    if (c.key === 'uuid_code') return `<th style="width:90px;">唯一码</th>`;
    if (c.key === 'stock') return `<th style="width:70px;">库存</th>`;
    if (c.key === 'unit_price' || c.key === 'freight') return `<th style="width:80px;">${c.label}</th>`;
    if (c.key === 'actions') return `<th style="width:220px;">操作</th>`;
    if (c.key === 'material_code') return `<th style="width:100px;">物料码</th>`;
    return `<th>${c.label}</th>`;
  }).join('');
  
  // 数据行
  const startSeq = (currentPage - 1) * PAGE_SIZE + 1;
  const rowsHtml = mats.map((m, idx) => {
    const seq = startSeq + idx;
    const checked = selectedIds.has(m.id);
    return `<tr class="mat-row ${checked ? 'selected' : ''}" data-id="${m.id}">
      <td><input type="checkbox" class="mat-check" value="${m.id}" ${checked ? 'checked' : ''} ${isGuest ? 'disabled' : ''} onchange="toggleSelect(${m.id}, this.checked)"></td>
      ${cols.map(c => {
        if (c.key === 'seq') return `<td>${seq}</td>`;
        if (c.key === 'thumb') return `<td>${m.thumb ?
          `<img class="thumb" src="/uploads/${m.thumb}" onclick="showThumb('${m.thumb}')" alt="缩略图">` :
          `<div class="thumb-placeholder">📦</div>`}</td>`;
        if (c.key === 'uuid_code') return `<td><code style="font-size:11px;">${m.uuid_code || m.uuid || '-'}</code></td>`;
        if (c.key === 'material_code') return `<td>${m.material_code || '-'}</td>`;
        if (c.key === 'name') return `<td><strong>${m.name||'-'}</strong></td>`;
        if (c.key === 'stock') return `<td><span class="badge ${m.stock<=0?'badge-danger':m.stock<=5?'badge-warning':'badge-success'}">${m.stock}</span></td>`;
        if (c.key === 'unit_price') return `<td>${m.unit_price > 0 ? '¥' + m.unit_price.toFixed(2) : '-'}</td>`;
        if (c.key === 'freight') return `<td>${m.freight > 0 ? '¥' + m.freight.toFixed(2) : '-'}</td>`;
        if (c.key === 'actions') {
          return `<td>
            <div class="action-group">
              ${canEdit() ? `<button class="btn btn-success btn-sm" onclick="openStockModal(${m.id},'in')">入库</button>` : ''}
              <button class="btn btn-warning btn-sm" onclick="openStockModal(${m.id},'out')" ${isGuest ? 'disabled' : ''}>领料</button>
              ${canEdit() ? `<button class="btn btn-info btn-sm" onclick="openStockModal(${m.id},'return')">还料</button>` : ''}
              ${canEdit() ? `<button class="btn btn-primary btn-sm" onclick="openEditModal(${m.id})">编辑</button>` : ''}
              <div class="dropdown">
                <button class="btn btn-default btn-sm dropdown-toggle" onclick="toggleDropdown('dd-${m.id}')">···</button>
                <div class="dropdown-menu" id="dd-${m.id}">
                  <button onclick="closeAllDropdowns();Router.navigate('material-detail', {id:${m.id}})">🔲 详情</button>
                  <button onclick="closeAllDropdowns();showQR(${m.id})">🔲 码</button>
                  <button onclick="closeAllDropdowns();openNote2(${m.id})">📝 备注2</button>
                  ${canDelete() ? `<button style="color:var(--danger);" onclick="closeAllDropdowns();deleteMaterial(${m.id})">🗑 删除</button>` : ''}
                </div>
              </div>
            </div>
          </td>`;
        }
        return `<td>${m[c.key] || '-'}</td>`;
      }).join('')}
    </tr>`;
  }).join('');
  
  // 更新表头
  document.getElementById('materialThead').innerHTML = theadHtml;
  tbody.innerHTML = rowsHtml;
}

function renderGridView(mats) {
  const grid = document.getElementById('gridView');
  if (!mats.length) {
    grid.innerHTML = '<div style="grid-column:1/-1;text-align:center;color:#999;padding:40px;">暂无物料数据</div>';
    return;
  }
  grid.innerHTML = mats.map(m => `
    <div class="grid-card" onclick="openEditModal(${m.id})">
      ${m.thumb ?
        `<img class="thumb-big" src="/uploads/${m.thumb}" alt="缩略图">` :
        `<div class="thumb-big" style="display:flex;align-items:center;justify-content:center;font-size:40px;">📦</div>`}
      <div class="mat-name">${m.name}</div>
      <div class="mat-sub">${m.category || ''} ${m.spec || ''}</div>
      <div class="mat-stock">库存：<span class="badge ${m.stock<=5?'badge-danger':'badge-success'}">${m.stock}</span></div>
    </div>`).join('');
}

function renderPagination() {
  const total = allMaterials.length;
  const pages = Math.ceil(total/PAGE_SIZE);
  const el = document.getElementById('matPagination');
  if (pages <= 1) { el.innerHTML=''; return; }
  let html = '';
  for(let i=1;i<=pages;i++) {
    html += `<button class="${i===currentPage?'active':''}" onclick="gotoPage(${i})">${i}</button>`;
  }
  el.innerHTML = `<span style="color:#999;font-size:13px;margin-right:8px;">共${total}条</span>` + html;
}

function gotoPage(p) {
  currentPage = p;
  selectedIds.clear();
  renderMaterials();
}

function setView(v) {
  currentView = v;
  document.getElementById('listView').style.display = v==='list'?'block':'none';
  document.getElementById('gridView').style.display = v==='grid'?'grid':'none';
  document.getElementById('btnList').classList.toggle('active', v==='list');
  document.getElementById('btnGrid').classList.toggle('active', v==='grid');
  selectedIds.clear();
  renderMaterials();
}

function toggleMoreFilters() {
  document.getElementById('moreFilters').classList.toggle('show');
}

function resetFilters() {
  ['fUuid','fCategory','fCategory2','fCategoryItem','fName','fSpec','fLocation','fChannel','fPurchaseChain']
    .forEach(id => document.getElementById(id).value = '');
  selectedIds.clear();
  searchMaterials();
}

function toggleSelect(id, checked) {
  if (checked) selectedIds.add(id);
  else selectedIds.delete(id);
  document.querySelector(`.mat-row[data-id="${id}"]`)?.classList.toggle('selected', checked);
  updateBatchBtns();
}

function toggleCheckAll(cb) {
  const isGuest = currentUser && currentUser.role === 'guest';
  if (isGuest) return;
  document.querySelectorAll('.mat-check:not(:disabled)').forEach(c => {
    c.checked = cb.checked;
    const id = parseInt(c.value);
    if (cb.checked) selectedIds.add(id);
    else selectedIds.delete(id);
    document.querySelector(`.mat-row[data-id="${id}"]`)?.classList.toggle('selected', cb.checked);
  });
  updateBatchBtns();
}

function updateBatchBtns() {
  const count = selectedIds.size;
  const isGuest = currentUser && currentUser.role === 'guest';
  const isAdmin = currentUser && currentUser.role === 'admin';
  const canBatchEdit = currentUser && ['admin', 'warehouse'].includes(currentUser.role);
  
  document.getElementById('batchEditBtn').style.display = (!isGuest && canBatchEdit && count > 0) ? 'inline-block' : 'none';
  document.getElementById('batchInBtn').style.display = (!isGuest && canBatchEdit && count > 0) ? 'inline-block' : 'none';
  document.getElementById('batchOutBtn').style.display = (!isGuest && canBatch() && count > 0) ? 'inline-block' : 'none';
  document.getElementById('batchReturnBtn').style.display = (!isGuest && canBatchEdit && count > 0) ? 'inline-block' : 'none';
  document.getElementById('batchDelBtn').style.display = (isAdmin && count > 0) ? 'inline-block' : 'none';
  document.getElementById('selectedCount').textContent = count > 0 ? `已选 ${count} 条` : '';
  
  // 全选复选框状态
  const allChecks = document.querySelectorAll('.mat-check');
  const enabledChecks = document.querySelectorAll('.mat-check:not(:disabled)');
  const checkAll = document.getElementById('checkAll');
  if (checkAll) {
    checkAll.disabled = isGuest;
    if (enabledChecks.length > 0) {
      checkAll.checked = selectedIds.size === enabledChecks.length;
    }
  }
}

async function batchDelete() {
  if (!canDelete()) return toast('权限不足', 'error');
  const ids = [...selectedIds];
  if (!confirm(`确认删除选中的 ${ids.length} 条物料？此操作不可撤销！`)) return;
  const res = await api('/api/materials/batch', {method:'DELETE', body:{ids}});
  if (res.success) {
    toast(`已删除 ${res.count} 条物料`);
    selectedIds.clear();
    searchMaterials();
  } else toast(res.error||'删除失败', 'error');
}

async function deleteMaterial(id) {
  if (!confirm('确认删除该物料？操作日志仍会保留。')) return;
  const res = await api(`/api/materials/${id}`, {method:'DELETE'});
  if (res.success) { toast('删除成功'); searchMaterials(); }
  else toast(res.error||'删除失败', 'error');
}

// ============ 新增/编辑物料 ============
function openAddModal() {
  if (!canEdit()) return toast('权限不足', 'error');
  currentMaterialId = null;
  document.getElementById('materialModalTitle').textContent = '新增物料';
  // 重置表单
  ['fmCategory','fmCategory2','fmCategoryItem','fmName','fmSpec','fmMaterialCode','fmLocation','fmChannel','fmPurchaseChain','fmNote','fmPhone'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });
  ['fmStockQty','fmUnitPrice','fmFreight'].forEach(id => document.getElementById(id).value='0');
  
  // 自动填充物料码年份
  const year = new Date().getFullYear().toString().slice(-2);
  document.getElementById('fmMaterialCode').value = year;
  document.getElementById('fmMaterialCode').maxLength = 6;
  
  // 重置缩略图
  document.getElementById('thumbPreview').innerHTML = `
    <div class="thumb-default" onclick="selectDefaultThumb(0)">图1</div>
    <div class="thumb-default" onclick="selectDefaultThumb(1)">图2</div>
    <div class="thumb-default" onclick="selectDefaultThumb(2)">图3</div>
  `;
  document.getElementById('thumbFileInput').value = '';
  
  // 重置采购链接
  initPurchaseLinks([]);
  
  // 重置备注2预览
  document.getElementById('note2Preview').innerHTML = '';
  
  openModal('materialModal');
}

async function openEditModal(id) {
  if (!canEdit()) return toast('权限不足', 'error');
  const mat = await api(`/api/materials/${id}`);
  currentMaterialId = id;
  document.getElementById('materialModalTitle').textContent = '编辑物料';
  document.getElementById('fmCategory').value = mat.category||'';
  document.getElementById('fmCategory2').value = mat.sub_category||mat.category2||'';
  document.getElementById('fmCategoryItem').value = mat.item_name||mat.category_item||'';
  document.getElementById('fmName').value = mat.name||'';
  document.getElementById('fmSpec').value = mat.spec||'';
  document.getElementById('fmMaterialCode').value = mat.material_code||'';
  document.getElementById('fmMaterialCode').maxLength = 6;
  document.getElementById('fmStockQty').value = mat.stock||mat.stock_qty||0;
  document.getElementById('fmUnitPrice').value = mat.unit_price||0;
  document.getElementById('fmFreight').value = mat.freight||0;
  document.getElementById('fmLocation').value = mat.location||'';
  document.getElementById('fmChannel').value = mat.channel||'';
  document.getElementById('fmPurchaseChain').value = mat.purchase_chain||'';
  document.getElementById('fmNote').value = mat.remark1||mat.note1||'';
  document.getElementById('fmPhone').value = mat.phone||'';
  
  // 加载缩略图预览
  const thumbPath = mat.thumb || mat.thumbnail;
  if (thumbPath) {
    document.getElementById('thumbPreview').innerHTML = `
      <img src="/uploads/${thumbPath}" class="thumb-preview-img" onclick="showThumb('${thumbPath}')">
      <button class="thumb-remove" onclick="removeThumb()">×</button>
    `;
  } else {
    document.getElementById('thumbPreview').innerHTML = `
      <div class="thumb-default" onclick="selectDefaultThumb(0)">图1</div>
      <div class="thumb-default" onclick="selectDefaultThumb(1)">图2</div>
      <div class="thumb-default" onclick="selectDefaultThumb(2)">图3</div>
    `;
  }
  document.getElementById('thumbFileInput').value = '';
  
  // 加载采购链接
  try {
    const links = JSON.parse(mat.purchase_links || '[]');
    initPurchaseLinks(links);
  } catch(e) {
    initPurchaseLinks([]);
  }
  
  // 加载备注2预览
  loadNote2Preview(id);
  
  openModal('materialModal');
}

async function saveMaterial() {
  const name = document.getElementById('fmName').value.trim();
  if (!name) return toast('请填写名称', 'error');
  
  const category = document.getElementById('fmCategory').value.trim();
  const category2 = document.getElementById('fmCategory2').value.trim();
  if (!category) return toast('请填写分类', 'error');
  if (!category2) return toast('请填写2级分类', 'error');
  
  // 物料码验证
  const materialCode = document.getElementById('fmMaterialCode').value.trim();
  if (materialCode && materialCode.length !== 6) {
    return toast('物料码必须为6位', 'error');
  }
  
  const data = {
    category: category,
    sub_category: category2,
    item_name: document.getElementById('fmCategoryItem').value.trim(),
    name: name,
    spec: document.getElementById('fmSpec').value.trim(),
    material_code: materialCode,
    stock: parseFloat(document.getElementById('fmStockQty').value) || 0,
    unit_price: parseFloat(document.getElementById('fmUnitPrice').value) || 0,
    freight: parseFloat(document.getElementById('fmFreight').value) || 0,
    location: document.getElementById('fmLocation').value.trim(),
    channel: document.getElementById('fmChannel').value.trim(),
    purchase_chain: document.getElementById('fmPurchaseChain').value.trim(),
    remark1: document.getElementById('fmNote').value.trim(),
    phone: document.getElementById('fmPhone').value.trim(),
    purchase_links: JSON.stringify(getPurchaseLinks())
  };
  
  let res;
  if (currentMaterialId) {
    res = await api(`/api/materials/${currentMaterialId}`, {method:'PUT', body:data});
  } else {
    res = await api('/api/materials', {method:'POST', body:data});
  }
  if (res.success||res.id) {
    const savedId = res.id || currentMaterialId;
    // 上传缩略图
    await uploadThumbnailIfNeeded(savedId);
    toast(currentMaterialId?'更新成功':'新增成功');
    closeModal('materialModal');
    searchMaterials();
  } else toast(res.error||'保存失败', 'error');
}

// 获取采购链接
function getPurchaseLinks() {
  const links = [];
  document.querySelectorAll('.purchase-link-input').forEach((input, i) => {
    const val = input.value.trim();
    if (val) links.push(val);
  });
  return links;
}

// 初始化采购链接
function initPurchaseLinks(links) {
  const container = document.getElementById('purchaseLinksContainer');
  container.innerHTML = '';
  const count = links.length || 1;
  for (let i = 0; i < Math.min(count, 5); i++) {
    addPurchaseLinkRow(links[i] || '');
  }
  updateAddLinkBtn();
}

// 添加采购链接行
function addPurchaseLinkRow(value='') {
  const container = document.getElementById('purchaseLinksContainer');
  const count = container.querySelectorAll('.purchase-link-row').length;
  if (count >= 5) return;
  
  const row = document.createElement('div');
  row.className = 'purchase-link-row';
  row.innerHTML = `
    <input type="url" class="form-control purchase-link-input" placeholder="请输入网址链接" value="${value}">
    <button class="btn btn-default btn-sm" onclick="removePurchaseLink(this)" title="删除">×</button>
  `;
  container.appendChild(row);
  updateAddLinkBtn();
}

// 删除采购链接行
function removePurchaseLink(btn) {
  const container = document.getElementById('purchaseLinksContainer');
  if (container.querySelectorAll('.purchase-link-row').length <= 1) return;
  btn.parentElement.remove();
  updateAddLinkBtn();
}

// 更新添加链接按钮状态
function updateAddLinkBtn() {
  const container = document.getElementById('purchaseLinksContainer');
  const addBtn = document.getElementById('addPurchaseLinkBtn');
  const count = container.querySelectorAll('.purchase-link-row').length;
  addBtn.style.display = count >= 5 ? 'none' : 'inline-block';
}

// ============ 批量编辑 ============
function openBatchEditModal() {
  if (!canEdit()) return toast('权限不足', 'error');
  if (selectedIds.size === 0) return toast('请先选择物料', 'error');
  document.getElementById('batchEditForm').reset();
  openModal('batchEditModal');
}

async function confirmBatchEdit() {
  const updates = {};
  ['bmCategory','bmCategory2','bmCategoryItem','bmLocation','bmChannel','bmPurchaseChain','bmNote'].forEach(id => {
    const v = document.getElementById(id).value.trim();
    if (v) {
      const key = id.replace('bm', '');
      const fieldMap = {
        'Category2': 'sub_category',
        'CategoryItem': 'item_name',
        'Note': 'remark1'
      };
      updates[fieldMap[key] || key.toLowerCase()] = v;
    }
  });
  const qty = document.getElementById('bmStockQty').value.trim();
  const price = document.getElementById('bmUnitPrice').value.trim();
  const freight = document.getElementById('bmFreight').value.trim();
  if (qty) updates.stock = parseFloat(qty);
  if (price) updates.unit_price = parseFloat(price);
  if (freight) updates.freight = parseFloat(freight);
  
  if (Object.keys(updates).length === 0) return toast('请填写要修改的字段', 'error');
  
  const res = await api('/api/materials/batch', {method:'PUT', body:{ids: [...selectedIds], updates}});
  if (res.success) {
    toast(`成功编辑 ${res.count} 条物料`);
    closeModal('batchEditModal');
    selectedIds.clear();
    searchMaterials();
  } else toast(res.error||'编辑失败', 'error');
}

// ============ 批量库存操作 ============
function openBatchStockModal(op) {
  if (!canBatch() || selectedIds.size === 0) return toast('请先选择物料', 'error');
  const labels = {in:'批量入库', out:'批量领料', return:'批量还料'};
  document.getElementById('batchStockModalTitle').textContent = labels[op];
  document.getElementById('batchStockOp').value = op;
  document.getElementById('batchStockQty').value = '';
  document.getElementById('batchStockRemark').value = '';
  document.getElementById('batchStockCount').textContent = selectedIds.size;
  openModal('batchStockModal');
}

async function confirmBatchStock() {
  const op = document.getElementById('batchStockOp').value;
  const qty = parseInt(document.getElementById('batchStockQty').value);
  const remark = document.getElementById('batchStockRemark').value;
  if (!qty || qty <= 0) return toast('请输入有效数量', 'error');
  
  const endpoints = {in:'/api/stock/batch-in', out:'/api/stock/batch-out', return:'/api/stock/batch-return'};
  const items = [...selectedIds].map(id => ({id}));
  const res = await api(endpoints[op], {method:'POST', body:{items, quantity: qty, remark}});
  
  if (res.success) {
    toast(`操作成功：${res.count} 条`);
    closeModal('batchStockModal');
    selectedIds.clear();
    searchMaterials();
    loadHome();
  } else toast(res.error||'操作失败', 'error');
}

// ============ 缩略图处理 ============
// 触发文件选择
function triggerThumbUpload() {
  document.getElementById('thumbFileInput').click();
}

// 文件选择后预览
function thumbFileSelected(input) {
  const file = input.files[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    toast('请选择图片文件', 'error');
    return;
  }
  
  const reader = new FileReader();
  reader.onload = function(e) {
    // 显示裁切弹窗
    showCropModal(e.target.result);
  };
  reader.readAsDataURL(file);
}

// 显示裁切弹窗
function showCropModal(imageSrc, cropTarget = 'material') {
  const image = document.getElementById('cropImage');
  cropTargetType = cropTarget;  // 保存裁切目标类型

  // 先销毁旧的裁切器
  if (cropperInstance) {
    cropperInstance.destroy();
    cropperInstance = null;
  }

  openModal('cropModal');
  document.getElementById('cropModeHint').textContent = '当前模式：移动图片';

  // 关键：先清空src，确保onload能重新触发
  image.src = '';
  image.removeAttribute('src');

  // 使用新Image对象预加载，确保onload可靠触发
  const tempImg = new Image();
  tempImg.onload = function() {
    // 预加载完成后再设置实际图片
    image.src = imageSrc;
    // 给DOM一点时间更新，然后初始化Cropper
    setTimeout(function() {
      initCropper();
    }, 100);
  };
  tempImg.onerror = function() {
    toast('图片加载失败', 'error');
  };
  tempImg.src = imageSrc;
}

// 初始化裁切器
function initCropper() {
  const image = document.getElementById('cropImage');

  // 如果已经初始化过，不再重复
  if (cropperInstance) {
    return;
  }

  // 确保图片已加载且有尺寸
  if (!image.complete || image.naturalWidth === 0) {
    console.log('图片尚未加载完成，延迟初始化');
    setTimeout(initCropper, 100);
    return;
  }

  try {
    const CropperClass = window.CropperCtor || Cropper;
    cropperInstance = new CropperClass(image, {
      aspectRatio: 1,           // 固定正方形比例
      viewMode: 0,             // 自由模式，图片可缩放到任意大小
      dragMode: 'move',        // 默认移动模式
      autoCropArea: 0.8,       // 默认裁切区域占图片80%
      minCropBoxWidth: 100,    // 最小裁切框宽度
      minCropBoxHeight: 100,   // 最小裁切框高度
      cropBoxMovable: true,    // 裁切框可移动
      cropBoxResizable: true,  // 允许拉伸（比例固定为1:1）
      toggleDragModeOnDblclick: true,  // 双击切换模式
      modal: true,             // 启用暗角遮罩
      guides: true,            // 显示辅助线
      center: true,            // 显示中心点
      highlight: true,         // 高亮裁切区域
      background: false,       // 背景网格
      responsive: true,        // 窗口调整时重新渲染
      restore: false,          // 窗口调整时恢复裁切框
      zoomOnWheel: true,       // 启用滚轮缩放
      wheelZoomRatio: 0.05,   // 滚轮缩放比例（越小越精细）
      minZoom: 0.05,           // 最小缩放（可缩小到更小）
      maxZoom: 3,              // 最大缩放
      ready: function() {
        console.log('Cropper ready, dragMode:', this.dragMode || 'move');
        updateCropModeHint('move');
      }
    });
    console.log('Cropper initialized successfully');
  } catch (e) {
    console.error('Cropper初始化失败:', e);
    toast('裁切器初始化失败', 'error');
  }
}

// 更新模式提示
function updateCropModeHint(mode) {
  const hint = document.getElementById('cropModeHint');
  if (hint) {
    hint.textContent = mode === 'move' ? '当前模式：移动图片' : '当前模式：调整选框';
  }
}

// 确认裁切
function confirmCrop() {
  if (!cropperInstance) return;
  
  // 获取裁切数据并生成标准正方形缩略图
  const croppedCanvas = cropperInstance.getCroppedCanvas({
    width: 1000,              // 标准缩略图尺寸
    height: 1000,
    imageSmoothingEnabled: true,
    imageSmoothingQuality: 'high'
  });
  
  if (!croppedCanvas) {
    toast('裁切失败，请重试', 'error');
    return;
  }
  
  const dataUrl = croppedCanvas.toDataURL('image/jpeg', 0.92);
  console.log('confirmCrop - cropTargetType:', cropTargetType, 'currentCropSlot:', currentCropSlot, 'dataUrl长度:', dataUrl.length);
  
  // 根据裁切目标类型处理
  if (cropTargetType === 'defaultThumb') {
    // 处理默认缩略图裁切
    const slot = currentCropSlot;
    if (slot) {
      defaultThumbPreviews[slot] = dataUrl;
      console.log('已保存裁切数据到 slot:', slot);
      const box = document.getElementById('defaultThumb' + slot);
      if (box) {
        box.innerHTML = '<img src="' + dataUrl + '" alt="缩略图' + slot + '">';
      }
      toast('缩略图裁切完成，请点击上传');
    }
  } else {
    // 处理物料缩略图（默认行为）
    const preview = document.getElementById('thumbPreview');
    preview.innerHTML = `
      <div class="thumb-preview-wrap">
        <img src="${dataUrl}" class="thumb-preview-img" onclick="showThumbCropped(this.src)">
        <button class="thumb-remove" onclick="resetThumbPreview()">×</button>
      </div>
    `;
    // 保存裁切后的数据（用于后续上传）
    document.getElementById('croppedThumbData').value = dataUrl;
    toast('缩略图裁切完成');
  }
  
  // 销毁裁切器
  cropperInstance.destroy();
  cropperInstance = null;
  
  closeModal('cropModal');
}

// 取消裁切
function cancelCrop() {
  if (cropperInstance) {
    cropperInstance.destroy();
    cropperInstance = null;
  }
  closeModal('cropModal');
  document.getElementById('thumbFileInput').value = '';
}

// 重置缩略图预览（显示后台配置的默认缩略图）
function resetThumbPreview() {
  const thumbs = frontendConfig.defaultThumbnails;
  let html = '';
  thumbs.forEach((url, i) => {
    if (url) {
      html += `<img src="${url}" class="thumb-default" onclick="selectDefaultThumb(${i})" alt="图${i+1}" style="cursor:pointer;">`;
    } else {
      html += `<div class="thumb-default" onclick="selectDefaultThumb(${i})">图${i+1}</div>`;
    }
  });
  document.getElementById('thumbPreview').innerHTML = html;
  document.getElementById('croppedThumbData').value = '';
  document.getElementById('thumbFileInput').value = '';
}

// 选择默认缩略图
function selectDefaultThumb(index) {
  const thumbUrl = frontendConfig.defaultThumbnails[index];
  if (thumbUrl) {
    document.getElementById('thumbPreview').innerHTML = `
      <img src="${thumbUrl}" class="thumb-preview-img">
      <button class="thumb-remove" onclick="resetThumbPreview()">×</button>
    `;
    document.getElementById('croppedThumbData').value = thumbUrl;
  } else {
    // 如果没有配置该槽位，使用占位图
    document.getElementById('thumbPreview').innerHTML = `
      <img src="/uploads/default_thumb_${index+1}.png" class="thumb-preview-img" onerror="this.parentElement.innerHTML='<div class=\\'thumb-default\\' style=\\'width:100%;height:100%\\'>图${index+1}</div><button class=\\'thumb-remove\\' onclick=\\'resetThumbPreview()\\'>×</button>'">
      <button class="thumb-remove" onclick="resetThumbPreview()">×</button>
    `;
    document.getElementById('croppedThumbData').value = `/uploads/default_thumb_${index+1}.png`;
  }
}

// 删除缩略图
function removeThumb() {
  resetThumbPreview();
}

// 显示裁切后的原图
function showThumbCropped(src) {
  const win = window.open('', '_blank');
  win.document.write(`<img src="${src}" style="max-width:100%;max-height:100vh;">`);
}

// 上传缩略图
async function uploadThumbnailIfNeeded(matId) {
  const croppedData = document.getElementById('croppedThumbData').value;
  if (!croppedData || croppedData.startsWith('/uploads/')) {
    // 使用默认图或已有图，不需要上传
    return;
  }
  
  // 转换dataURL为文件
  const arr = croppedData.split(',');
  const mime = arr[0].match(/:(.*?);/)[1];
  const bstr = atob(arr[1]);
  let n = bstr.length;
  const u8arr = new Uint8Array(n);
  while(n--) u8arr[n] = bstr.charCodeAt(n);
  const file = new File([u8arr], 'thumb.jpg', {type: mime});
  
  const formData = new FormData();
  formData.append('file', file);
  
  const res = await fetch(`/api/thumbnail/${matId}`, {
    method: 'POST',
    body: formData,
    credentials: 'same-origin'
  }).then(r => r.json());
  
  if (res.success) {
    toast('缩略图上传成功');
  }
}

// 加载备注2预览
async function loadNote2Preview(matId) {
  const items = await api(`/api/note2/${matId}`);
  const preview = document.getElementById('note2Preview');
  if (!items.length) {
    preview.innerHTML = '<span style="color:#ccc;">暂无备注2</span>';
    return;
  }
  
  let html = '';
  const images = items.filter(i => i.item_type === 'image').slice(0, 3);
  const files = items.filter(i => i.item_type === 'file');
  
  if (images.length) {
    html += images.map(i => `<img src="/uploads/${i.file_path}" class="note2-preview-thumb">`).join('');
  }
  if (files.length) {
    html += `<span class="note2-preview-file">📎 ${files.length}个附件</span>`;
  }
  if (items.some(i => i.item_type === 'text')) {
    html += `<span class="note2-preview-text">有文字</span>`;
  }
  
  preview.innerHTML = html || '<span style="color:#ccc;">暂无备注2</span>';
}

// 打开备注2编辑弹窗
async function openNote2Editor() {
  if (!currentMaterialId) {
    toast('请先保存物料后再编辑备注2', 'error');
    return;
  }
  await loadNote2();
  document.getElementById('note2Type').onchange = () => {
    const t = document.getElementById('note2Type').value;
    document.getElementById('note2Text').style.display = t==='text'?'block':'none';
    document.getElementById('note2FileBtn').style.display = t!=='text'?'block':'none';
  };
  openModal('note2Modal');
}

// 查看缩略图历史
async function viewThumbHistory() {
  if (!currentMaterialId) {
    toast('请先选择物料', 'error');
    return;
  }
  const history = await api(`/api/thumbnail/${currentMaterialId}`);
  const container = document.getElementById('thumbHistoryList');
  
  if (!history.length) {
    container.innerHTML = '<p style="color:#999;text-align:center;">暂无历史记录</p>';
  } else {
    container.innerHTML = history.map(h => `
      <div class="thumb-history-item">
        <img src="/uploads/${h.file_path}" class="thumb-history-img">
        <div class="thumb-history-info">
          <div>${h.uploaded_at}</div>
          <div>${h.uploaded_by}</div>
        </div>
      </div>
    `).join('');
  }
  
  openModal('thumbHistoryModal');
}

// ============ 模板联想 ============
async function loadSuggest(fieldType, inputId, dlId) {
  const q = document.getElementById(inputId).value;
  const data = await api(`/api/templates/${fieldType}?q=${encodeURIComponent(q)}`);
  const dl = document.getElementById(dlId);
  if (!data.length) { dl.classList.remove('show'); return; }
  dl.innerHTML = data.map(d => `<div class="dl-item" onmousedown="selectSuggest('${inputId}','${dlId}',this)">${d.value}<span style="color:#ccc;font-size:11px;">${d.use_count}次</span></div>`).join('');
  dl.classList.add('show');
  document.getElementById(inputId).onblur = () => setTimeout(() => dl.classList.remove('show'), 200);
}

function selectSuggest(inputId, dlId, el) {
  document.getElementById(inputId).value = el.firstChild.textContent.trim();
  document.getElementById(dlId).classList.remove('show');
}

// ============ 库存操作 ============
async function openStockModal(id, op) {
  const mat = allMaterials.find(m=>m.id===id) || await api(`/api/materials/${id}`);
  currentMaterialId = id;
  stockOperation = op;
  const labels = {in:'入库', out:'领料', return:'还料'};
  document.getElementById('stockModalTitle').textContent = labels[op];
  document.getElementById('stockConfirmBtn').textContent = labels[op];
  document.getElementById('stockMatName').value = `${mat.name} · ${mat.spec}`;
  document.getElementById('stockCurrent').value = mat.stock || mat.stock_qty || 0;
  document.getElementById('stockQty').value = '';
  document.getElementById('stockRemark').value = '';
  openModal('stockModal');
}

async function confirmStock() {
  const qty = parseInt(document.getElementById('stockQty').value);
  if (!qty || qty <= 0) return toast('请输入有效数量', 'error');
  const endpoints = {in:'/api/stock/in', out:'/api/stock/out', return:'/api/stock/return'};
  const res = await api(endpoints[stockOperation], {method:'POST', body:{
    material_id: currentMaterialId, quantity: qty,
    remark: document.getElementById('stockRemark').value
  }});
  if (res.success) {
    toast(`操作成功，当前库存：${res.stock_after}`);
    closeModal('stockModal');
    searchMaterials();
    loadHome();
  } else toast(res.error||'操作失败', 'error');
}

// ============ 条码/二维码 ============
async function showQR(id) {
  const mat = await api(`/api/materials/${id}`);
  let html = `<p style="margin-bottom:12px;color:#555;">物料：${mat.name} · ${mat.material_code}</p>`;
  if (mat.qrcode_path) html += `<div><div style="font-weight:600;margin-bottom:4px;">二维码</div><img src="/data/${mat.qrcode_path}" alt="二维码"></div>`;
  if (mat.barcode_path) html += `<div style="margin-top:12px;"><div style="font-weight:600;margin-bottom:4px;">条形码</div><img src="/data/${mat.barcode_path}" style="max-width:100%;"></div>`;
  if (!mat.qrcode_path && !mat.barcode_path) html += '<p style="color:#999;">暂无条码（物料码生成后自动生成）</p>';
  document.getElementById('qrModalBody').innerHTML = html;
  openModal('qrModal');
}

function showThumb(filename) {
  const win = window.open('', '_blank');
  win.document.write(`<img src="/uploads/${filename}" style="max-width:100%;max-height:100vh;">`);
}

// ============ 备注2 ============
async function openNote2(id) {
  note2MaterialId = id;
  await loadNote2();
  document.getElementById('note2Type').onchange = () => {
    const t = document.getElementById('note2Type').value;
    document.getElementById('note2Text').style.display = t==='text'?'block':'none';
    document.getElementById('note2FileBtn').style.display = t!=='text'?'block':'none';
  };
  openModal('note2Modal');
}

async function loadNote2() {
  const items = await api(`/api/note2/${note2MaterialId}`);
  const list = document.getElementById('note2List');
  if (!items.length) { list.innerHTML = '<p style="color:#999;text-align:center;">暂无内容，在下方添加</p>'; return; }
  list.innerHTML = items.map(item => {
    if (item.item_type === 'text') return `<div class="note2-item"><p>${item.content}</p><div style="color:#ccc;font-size:11px;margin-top:4px;">${item.created_at}</div></div>`;
    if (item.item_type === 'image') return `<div class="note2-item"><img src="/uploads/${item.file_path}" style="max-width:100%;border-radius:4px;"><div style="color:#ccc;font-size:11px;margin-top:4px;">${item.created_at}</div></div>`;
    return `<div class="note2-item">📎 <a href="/uploads/${item.file_path}" download="${item.file_path}">${item.file_path}</a><div style="color:#ccc;font-size:11px;margin-top:4px;">${item.created_at}</div></div>`;
  }).join('');
}

function note2FileSelected() {
  const f = document.getElementById('note2File').files[0];
  if (f) document.getElementById('note2FileBtn').textContent = f.name;
}

async function addNote2Item() {
  const itemType = document.getElementById('note2Type').value;
  const formData = new FormData();
  formData.append('item_type', itemType);
  if (itemType === 'text') {
    const text = document.getElementById('note2Text').value.trim();
    if (!text) return toast('请输入文字内容', 'error');
    formData.append('content', text);
  } else {
    const file = document.getElementById('note2File').files[0];
    if (!file) return toast('请选择文件', 'error');
    formData.append('file', file);
  }
  const res = await fetch(`/api/note2/${note2MaterialId}`, {method:'POST', body:formData, credentials:'same-origin'}).then(r=>r.json());
  if (res.success) { toast('添加成功'); document.getElementById('note2Text').value=''; await loadNote2(); }
  else toast(res.error||'添加失败', 'error');
}

// ============ 操作日志 ============
async function searchLogs() {
  const qs = [
    ['operation_type', document.getElementById('logType').value],
    ['material_name', document.getElementById('logMatName').value],
    ['operator', document.getElementById('logOperator').value],
    ['date_from', document.getElementById('logDateFrom').value],
    ['date_to', document.getElementById('logDateTo').value],
  ].filter(([,v])=>v).map(([k,v])=>`${k}=${encodeURIComponent(v)}`).join('&');
  const logs = await api('/api/logs?' + qs);
  const tbody = document.getElementById('logTbody');
  if (!logs.length) { tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#999;padding:30px;">暂无日志</td></tr>'; return; }
  tbody.innerHTML = logs.map(l => `
    <tr>
      <td style="font-size:12px;">${l.operated_at}</td>
      <td><span class="badge ${l.operation_type==='入库'?'badge-success':l.operation_type==='领料'?'badge-danger':l.operation_type==='还料'?'badge-info':'badge-warning'}">${l.operation_type}</span></td>
      <td>${l.material_name}</td>
      <td><code>${l.material_code||''}</code></td>
      <td>${l.quantity}</td>
      <td>${l.stock_before}</td>
      <td>${l.stock_after}</td>
      <td>${l.operator}</td>
      <td style="color:#999;">${l.remark||''}</td>
    </tr>`).join('');
}

function resetLogFilters() {
  ['logType','logMatName','logOperator','logDateFrom','logDateTo'].forEach(id => document.getElementById(id).value='');
  searchLogs();
}

// ============ 个人信息页面 ============
async function loadProfile() {
  if (!currentUser) return;

  // 后端返回的中文角色名
  const roleLabels = {'管理员':'管理员', '库管':'库管', '领料员':'领料员', '访客':'访客'};
  document.getElementById('profileUsername').textContent = currentUser.username;
  document.getElementById('profileRealName').textContent = currentUser.real_name || '未设置';
  document.getElementById('profileRole').textContent = '角色：' + (roleLabels[currentUser.role] || currentUser.role);
  document.getElementById('profileCreated').textContent = '创建时间：' + (currentUser.created_at || '-').slice(0, 10);

  // 加载头像
  const avatarEl = document.getElementById('profileAvatar');
  if (currentUser.avatar) {
    avatarEl.innerHTML = `<img src="${currentUser.avatar}" style="width:64px;height:64px;border-radius:50%;object-fit:cover;">`;
  } else {
    avatarEl.textContent = currentUser.username[0].toUpperCase();
  }

  // 清空密码输入框
  document.getElementById('profileOldPass').value = '';
  document.getElementById('profileNewPass').value = '';
  document.getElementById('profileConfirmPass').value = '';

  // 仅管理员显示用户管理区域（使用中文角色名）
  const userManageEl = document.getElementById('profileUserManage');
  if (userManageEl) {
    userManageEl.style.display = currentUser.role === '管理员' ? 'block' : 'none';
  }

  // 加载用户列表和角色列表（仅管理员）
  if (currentUser.role === '管理员') {
    await Promise.all([
      loadProfileUsers(),
      loadRolesForSelect()  // 预加载角色列表供新增用户使用
    ]);
  }
}

// ============ 头像上传 ============
let avatarCropper = null;

function avatarFileSelected(input) {
  if (!input.files || !input.files[0]) return;
  const file = input.files[0];
  if (!file.type.startsWith('image/')) {
    toast('请选择图片文件', 'error');
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    toast('图片大小不能超过5MB', 'error');
    return;
  }

  // 显示裁切弹窗
  const reader = new FileReader();
  reader.onload = function(e) {
    const img = document.getElementById('avatarCropImage');
    img.src = e.target.result;
    openModal('avatarCropModal');
    
    // 初始化裁切器
    if (avatarCropper) avatarCropper.destroy();
    avatarCropper = new window.CropperCtor(img, {
      aspectRatio: 1,
      viewMode: 0,               // 无限制模式，允许自由缩放
      dragMode: 'move',
      autoCropArea: 0.8,         // 默认裁切区域80%
      restore: false,
      guides: true,
      center: true,
      highlight: false,
      cropBoxMovable: true,
      cropBoxResizable: true,
      toggleDragModeOnDblclick: false
    });
    
    // 监听缩放事件，自定义限制缩放范围
    img.addEventListener('zoom', function(e) {
      const ratio = e.detail.ratio;
      // 限制缩放范围：0.05 ~ 10
      if (ratio < 0.05 || ratio > 10) {
        e.preventDefault();
      }
    });
  };
  reader.readAsDataURL(file);
}

function closeAvatarCrop() {
  closeModal('avatarCropModal');
  if (avatarCropper) {
    avatarCropper.destroy();
    avatarCropper = null;
  }
  document.getElementById('avatarFileInput').value = '';
}

// ============ 头像放大查看 ============
function viewAvatarLarge() {
  if (!currentUser || !currentUser.avatar) return;
  
  const img = document.getElementById('avatarLargeImage');
  img.src = currentUser.avatar;
  openModal('avatarLargeModal');
}

async function cropAndUploadAvatar() {
  if (!avatarCropper) return;
  
  const canvas = avatarCropper.getCroppedCanvas({
    width: 200,
    height: 200,
    imageSmoothingEnabled: true,
    imageSmoothingQuality: 'high'
  });
  
  const imageData = canvas.toDataURL('image/jpeg', 0.9);
  
  try {
    const res = await api('/api/me/avatar', {
      method: 'POST',
      body: { imageData }
    });
    
    if (res.success) {
      toast('头像上传成功');
      // 更新当前用户头像
      currentUser.avatar = res.avatar_url;
      document.getElementById('profileAvatar').innerHTML = `<img src="${res.avatar_url}" style="width:64px;height:64px;border-radius:50%;object-fit:cover;">`;
      // 更新顶部头像
      const topAvatar = document.getElementById('topAvatar');
      if (topAvatar) topAvatar.innerHTML = `<img src="${res.avatar_url}" style="width:32px;height:32px;border-radius:50%;object-fit:cover;">`;
      closeAvatarCrop();
    } else {
      toast(res.error || '上传失败', 'error');
    }
  } catch (err) {
    toast('上传失败: ' + err.message, 'error');
  }
}

// V3.4: 修改密码 - 添加确认密码字段
async function changePassword() {
  const oldPass = document.getElementById('profileOldPass').value;
  const newPass = document.getElementById('profileNewPass').value;
  const confirmPass = document.getElementById('profileConfirmPass').value;

  if (!oldPass || !newPass || !confirmPass) {
    return toast('请填写所有密码字段', 'error');
  }
  if (newPass.length < 6) {
    return toast('新密码至少6位字符', 'error');
  }
  if (newPass !== confirmPass) {
    return toast('两次输入的新密码不一致', 'error');
  }

  const res = await api('/api/me/password', {
    method: 'PUT',
    body: { old_password: oldPass, new_password: newPass, confirm_password: confirmPass }
  });

  if (res.success) {
    toast('密码修改成功，请重新登录');
    // 清空输入框
    document.getElementById('profileOldPass').value = '';
    document.getElementById('profileNewPass').value = '';
    document.getElementById('profileConfirmPass').value = '';
    // 延迟登出
    setTimeout(() => doLogout(), 1500);
  } else {
    toast(res.error || '密码修改失败', 'error');
  }
}

// ============ 用户管理（移入个人信息页） ============
// V3.4: 使用 role_name 字段
async function loadProfileUsers() {
  const users = await api('/api/users');
  const tbody = document.getElementById('profileUserTbody');
  if (!tbody) return;
  if (users.error) { tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:#999;">${users.error}</td></tr>`; return; }
  tbody.innerHTML = users.map(u => {
    const roleName = u.role_name || '未知';
    return `<tr>
      <td>${u.id}</td>
      <td>${u.username}</td>
      <td>${u.real_name || '-'}</td>
      <td><span class="badge badge-primary">${roleName}</span></td>
      <td style="font-size:12px;color:#999;">${(u.created_at||'').slice(0,10)}</td>
      <td>${u.username!=='admin'?`<button class="btn btn-danger btn-sm" onclick="deleteUser(${u.id})">删除</button>`:''}</td>
    </tr>`;
  }).join('');
}

// V3.4: 用户管理 - 使用 role_id 和 confirm_password
function openAddUserModal() { 
  // 清空表单
  document.getElementById('newUsername').value = '';
  document.getElementById('newRealName').value = '';
  document.getElementById('newPassword').value = '';
  document.getElementById('newPasswordConfirm').value = '';
  // 动态加载角色列表（包括自定义角色）
  loadRolesForSelect();
  openModal('addUserModal'); 
}

async function createUser() {
  const username = document.getElementById('newUsername').value.trim();
  const realName = document.getElementById('newRealName').value.trim();
  const password = document.getElementById('newPassword').value;
  const passwordConfirm = document.getElementById('newPasswordConfirm').value;
  const roleId = parseInt(document.getElementById('newRole').value);
  
  // 验证
  if (!username) return toast('用户名不能为空', 'error');
  if (!realName) return toast('真实姓名不能为空', 'error');
  if (password.length < 6) return toast('密码至少6位字符', 'error');
  if (password !== passwordConfirm) return toast('两次输入的密码不一致', 'error');
  if (!roleId) return toast('请选择角色', 'error');
  
  const res = await api('/api/users', {method:'POST', body:{
    username: username,
    real_name: realName,
    password: password,
    confirm_password: passwordConfirm,
    role_id: roleId
  }});
  if (res.success) { 
    toast('用户创建成功'); 
    closeModal('addUserModal'); 
    loadProfileUsers(); 
  }
  else toast(res.error||'创建失败', 'error');
}

async function deleteUser(id) {
  if (!confirm('确认删除该用户？')) return;
  const res = await api(`/api/users/${id}`, {method:'DELETE'});
  if (res.success) { toast('用户已删除'); loadProfileUsers(); }
  else toast(res.error||'删除失败', 'error');
}

// ============ 后台管理 ============
let currentTemplateType = 'category';

function initAdminPage() {
  if (adminVerified) {
    showAdminContent();
  } else {
    document.getElementById('adminVerifyWrap').style.display = 'block';
    document.getElementById('adminContent').style.display = 'none';
    document.getElementById('adminVerifyPass').value = '';
  }
}

async function doAdminVerify() {
  const pwd = document.getElementById('adminVerifyPass').value.trim();
  if (!pwd) return toast('请输入密码', 'error');
  const res = await api('/api/admin/verify', {method:'POST', body:{password: pwd}});
  if (res.success) {
    adminVerified = true;
    showAdminContent();
  } else {
    toast(res.error || '验证失败', 'error');
  }
}

function showAdminContent() {
  document.getElementById('adminVerifyWrap').style.display = 'none';
  document.getElementById('adminContent').style.display = 'block';
  loadAdminLogo();
  loadAdminFields();
  // 模板管理延迟加载，等用户切换到该tab时再加载
}

// ============ 加载前端配置（默认缩略图等） ============
let frontendConfig = {
  defaultThumbnails: ['', '', '']
};

async function loadFrontendConfig() {
  // 加载默认缩略图配置
  const thumbs = await api('/api/admin/default-thumb');
  if (thumbs && !thumbs.error) {
    frontendConfig.defaultThumbnails = ['', '', ''];
    thumbs.forEach(item => {
      if (item.slot >= 1 && item.slot <= 3) {
        frontendConfig.defaultThumbnails[item.slot - 1] = item.url;
      }
    });
  }
  // 登录后首次加载，更新缩略图预览
  resetThumbPreview();
}

// ============ 模板管理 ============
async function loadTemplateList(type) {
  currentTemplateType = type;
  const data = await api(`/api/templates/manage/${type}`);
  const list = document.getElementById('templateList');
  
  if (!data.length) {
    list.innerHTML = '<p style="color:#999;text-align:center;padding:40px;">暂无记录</p>';
    return;
  }
  
  list.innerHTML = data.map(t => `
    <div class="template-item" data-value="${t.value}">
      <div class="template-item-info">
        <div class="template-item-value">${t.value}</div>
        <div class="template-item-meta">使用 ${t.use_count} 次 · 最后使用：${t.last_used_at || '从未'}</div>
      </div>
      <div class="template-item-actions">
        <button class="btn btn-default btn-sm" onclick="editTemplate('${type}', '${t.value}')">编辑</button>
        <button class="btn btn-danger btn-sm" onclick="deleteTemplate('${type}', '${t.value}')">删除</button>
      </div>
    </div>
  `).join('');
}

function switchTemplateType(type, btn) {
  document.querySelectorAll('.template-type-tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  loadTemplateList(type);
}

async function editTemplate(type, oldValue) {
  const newValue = prompt(`修改 "${oldValue}" 为：`, oldValue);
  if (!newValue || newValue === oldValue) return;
  
  const res = await api(`/api/templates/${type}/merge`, {
    method: 'POST',
    body: { source: oldValue, target: newValue }
  });
  
  if (res.success) {
    toast('修改成功');
    loadTemplateList(type);
  } else {
    toast(res.error || '修改失败', 'error');
  }
}

async function deleteTemplate(type, value) {
  if (!confirm(`确认删除模板项 "${value}"？`)) return;
  
  const res = await api(`/api/templates/${type}/${value}`, { method: 'DELETE' });
  
  if (res.success) {
    toast('删除成功');
    loadTemplateList(type);
  } else {
    toast(res.error || '删除失败', 'error');
  }
}

function switchAdminTab(tab, el) {
  document.querySelectorAll('.admin-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.admin-tab-panel').forEach(p => p.style.display = 'none');
  if (el) el.classList.add('active');
  const panelId = 'adminTab-' + tab;
  const panel = document.getElementById(panelId);
  if (panel) panel.style.display = 'block';
  
  // 更新 URL hash（用于刷新后恢复状态）
  const { params } = Router.getCurrent();
  if (tab !== 'logo') {
    Router.navigate('admin', { tab: tab });
  } else {
    Router.navigate('admin');
  }
  
  // 切换到模板管理tab时加载数据
  if (tab === 'templates') {
    loadTemplateList(currentTemplateType);
  }
  // 切换到默认缩略图tab时加载数据
  if (tab === 'thumbnails') {
    loadDefaultThumbnails();
  }
  // 切换到角色权限tab时加载数据
  if (tab === 'permissions') {
    loadRolePermissions();
  }
}

async function loadAdminLogo() {
  const res = await api('/api/admin/logo');
  if (res.has_logo) {
    document.getElementById('logoPreviewPlaceholder').style.display = 'none';
    document.getElementById('logoPreviewImg').src = res.logo_url + '?t=' + Date.now();
    document.getElementById('logoPreviewImg').style.display = 'block';
  } else {
    document.getElementById('logoPreviewPlaceholder').style.display = 'block';
    document.getElementById('logoPreviewImg').style.display = 'none';
  }
}

function previewLogoFile() {
  const file = document.getElementById('logoFileInput').files[0];
  if (!file) return;
  document.getElementById('logoFileName').textContent = file.name;
  const reader = new FileReader();
  reader.onload = e => {
    document.getElementById('logoPreviewPlaceholder').style.display = 'none';
    document.getElementById('logoPreviewImg').src = e.target.result;
    document.getElementById('logoPreviewImg').style.display = 'block';
  };
  reader.readAsDataURL(file);
}

async function uploadLogo() {
  const file = document.getElementById('logoFileInput').files[0];
  if (!file) return toast('请先选择图片文件', 'error');
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch('/api/admin/logo', {method:'POST', body:formData, credentials:'same-origin'}).then(r=>r.json());
  if (res.success) {
    toast('Logo 上传成功');
    loadAdminLogo();
    loadBrandLogo();
    document.getElementById('logoFileName').textContent = '未选择文件';
  } else {
    toast(res.error || '上传失败', 'error');
  }
}

async function loadAdminFields() {
  const fields = await api('/api/admin/fields');
  const tbody = document.getElementById('fieldsTbody');
  if (fields.error) { tbody.innerHTML = `<tr><td colspan="3" style="text-align:center;color:#999;">${fields.error}</td></tr>`; return; }
  tbody.innerHTML = fields.map(f => `
    <tr>
      <td><code>${f.name}</code></td>
      <td>${f.type}</td>
      <td><span class="badge ${f.is_system ? 'badge-info' : 'badge-success'}">${f.is_system ? '系统字段' : '自定义字段'}</span></td>
    </tr>`).join('');
}

async function addDbField() {
  const name = document.getElementById('newFieldName').value.trim();
  const type = document.getElementById('newFieldType').value;
  const def = document.getElementById('newFieldDefault').value.trim();
  if (!name) return toast('请填写字段名', 'error');
  if (!confirm(`确认向 materials 表新增字段：${name} (${type})？此操作不可撤销。`)) return;
  const res = await api('/api/admin/fields', {method:'POST', body:{field_name:name, field_type:type, field_default:def}});
  if (res.success) {
    toast(`字段 ${name} 添加成功`);
    document.getElementById('newFieldName').value = '';
    document.getElementById('newFieldDefault').value = '';
    loadAdminFields();
  } else {
    toast(res.error || '添加失败', 'error');
  }
}

// ============ 键盘快捷键 ============
document.addEventListener('keydown', e => {
  if (e.key==='Escape') {
    document.querySelectorAll('.modal-overlay.show').forEach(m => m.classList.remove('show'));
    document.querySelectorAll('.custom-datalist.show').forEach(d => d.classList.remove('show'));
    closeAllDropdowns();
  }
});

// ============ 初始化 ============
document.addEventListener('DOMContentLoaded', function() {
  const loginPass = document.getElementById('loginPass');
  if (loginPass) {
    loginPass.addEventListener('keydown', e => { if(e.key==='Enter') doLogin(); });
  }
  checkLogin().catch(err => {
    console.error('初始化登录检查失败:', err);
    const loginPage = document.getElementById('loginPage');
    const appLayout = document.getElementById('appLayout');
    if (loginPage) loginPage.style.display = 'flex';
    if (appLayout) appLayout.style.display = 'none';
  });
});

// ============ 默认缩略图管理 ============
let defaultThumbPreviews = {};
let currentCropSlot = null;  // 当前裁切的默认缩略图槽位

async function loadDefaultThumbnails() {
  const res = await api('/api/admin/default-thumb');
  if (!res || res.error) return;

  for (const item of res) {
    const box = document.getElementById('defaultThumb' + item.slot);
    if (!box) continue;

    if (item.url) {
      box.innerHTML = '<img src="' + item.url + '?t=' + Date.now() + '" alt="缩略图' + item.slot + '">';
    } else {
      box.innerHTML = '<span class="default-thumb-placeholder">暂无图片</span>';
    }
  }
}

function onDefaultThumbSelected(input, slot) {
  const file = input.files[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    toast('请选择图片文件', 'error');
    return;
  }
  
  // 保存当前裁切的槽位
  currentCropSlot = slot;
  console.log('选择文件 slot:', slot, 'file:', file.name);
  
  const reader = new FileReader();
  reader.onload = e => {
    defaultThumbPreviews[slot] = e.target.result;
    console.log('已读取文件数据，准备显示裁切弹窗');
    // 显示裁切弹窗
    showCropModal(e.target.result, 'defaultThumb');
  };
  reader.readAsDataURL(file);
}

async function uploadDefaultThumb(slot) {
  // 检查是否有裁切后的图片数据
  const croppedData = defaultThumbPreviews[slot];
  console.log('=== uploadDefaultThumb 开始 ===');
  console.log('slot:', slot);
  console.log('croppedData类型:', typeof croppedData);
  console.log('croppedData长度:', croppedData ? croppedData.length : 0);
  console.log('defaultThumbPreviews keys:', JSON.stringify(Object.keys(defaultThumbPreviews)));
  
  if (!croppedData) {
    console.log('错误：没有裁切数据');
    return toast('请先选择图片', 'error');
  }

  let res;
  if (croppedData.startsWith && croppedData.startsWith('data:')) {
    // 使用裁切后的base64数据上传
    console.log('准备发送JSON请求');
    try {
      const payload = { imageData: croppedData };
      console.log('发送数据前100字符:', croppedData.substring(0, 100));
      
      const response = await fetch('/api/admin/default-thumbnails/' + slot, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });
      console.log('响应状态:', response.status);
      res = await response.json();
      console.log('响应数据:', res);
    } catch (e) {
      console.error('请求失败:', e);
      return toast('上传失败，请重试', 'error');
    }
  } else {
    // 降级：使用原始文件上传
    console.log('使用文件上传模式');
    const input = document.getElementById('defaultThumbFile' + slot);
    const file = input.files[0];
    if (!file) return toast('请先选择图片', 'error');
    
    const formData = new FormData();
    formData.append('file', file);
    try {
      res = await fetch('/api/admin/default-thumbnails/' + slot, {
        method: 'POST',
        body: formData
      }).then(r => r.json());
    } catch (e) {
      console.error('上传失败:', e);
      return toast('上传失败，请重试', 'error');
    }
  }

  if (res.success) {
    console.log('上传成功');
    toast('上传成功');
    // 清除裁切数据
    delete defaultThumbPreviews[slot];
    // 清除file input
    document.getElementById('defaultThumbFile' + slot).value = '';
    loadDefaultThumbnails();
    loadFrontendConfig();
  } else {
    console.log('上传失败:', res.error);
    toast(res.error || '上传失败', 'error');
  }
  console.log('=== uploadDefaultThumb 结束 ===');
}

async function resetDefaultThumbs() {
  openConfirmModal('确认恢复', '确认恢复系统默认缩略图？此操作将清除所有自定义缩略图。', async (confirmed) => {
    if (!confirmed) return;
    const res = await api('/api/admin/default-thumb/reset', { method: 'POST' });
    if (res.success) {
      toast('已恢复系统默认');
      loadDefaultThumbnails();
      loadFrontendConfig();
    } else {
      toast(res.error || '操作失败', 'error');
    }
  });
}

// ============ 角色权限管理 ============
let currentPermRole = 'admin';
let permRoleOriginalData = {};
let currentPermRoleId = 1;

async function loadRolePermissions() {
  // 获取所有角色列表
  const rolesRes = await api('/api/roles');
  if (!rolesRes || rolesRes.error) {
    toast('加载角色列表失败: ' + (rolesRes?.error || '未知错误'), 'error');
    return;
  }
  
  // 获取每个角色的权限
  const allPerms = [];
  for (const role of rolesRes) {
    const permRes = await api(`/api/roles/${role.id}/permissions`);
    if (permRes && !permRes.error) {
      allPerms.push({
        role: role.name,
        role_id: role.id,
        is_custom: !role.is_builtin,
        permissions: permRes.permissions || {}
      });
    }
  }

  permRoleOriginalData = {};
  for (const item of res) {
    permRoleOriginalData[item.role] = { ...item.permissions };
    permRoleOriginalData[item.role_id] = { ...item.permissions };
  }

  // 更新自定义角色标签页
  updateCustomRoleTabs(res);
  
  // 默认显示admin
  switchPermRole('admin', document.querySelector('.perm-role-tab'));
}

function updateCustomRoleTabs(roles) {
  // 移除旧的自定义角色标签（保留预置的4个和"自定义"按钮）
  const tabsContainer = document.querySelector('.perm-role-tabs');
  if (!tabsContainer) return;
  
  // 保留前5个（admin, warehouse, picker, guest, 自定义）
  const presetTabs = tabsContainer.querySelectorAll('.perm-role-tab');
  const customTabs = [];
  presetTabs.forEach(tab => {
    if (!['admin', 'warehouse', 'picker', 'guest'].includes(tab.textContent.replace(/[\u4e00-\u9fa5]/g, '').trim())) {
      // 这是自定义标签或"自定义"按钮
    }
  });
  
  // 添加自定义角色标签
  let customTab = tabsContainer.querySelector('.custom-role-add-btn');
  if (!customTab) {
    customTab = document.createElement('button');
    customTab.className = 'perm-role-tab custom-role-add-btn';
    customTab.textContent = '+';
    customTab.title = '添加自定义角色';
    customTab.onclick = () => showAddCustomRoleDialog();
    tabsContainer.appendChild(customTab);
  }
  
  // 更新自定义角色列表（删除旧标签）
  tabsContainer.querySelectorAll('.perm-role-tab[data-custom]').forEach(el => el.remove());
  
  // 添加自定义角色标签
  roles.filter(r => r.is_custom).forEach(role => {
    const tab = document.createElement('button');
    tab.className = 'perm-role-tab';
    tab.setAttribute('data-custom', 'true');
    tab.setAttribute('data-role-id', role.role_id);
    tab.textContent = role.role;
    tab.onclick = () => switchPermRole(role.role, tab);
    tabsContainer.insertBefore(tab, customTab);
  });
}

function showAddCustomRoleDialog() {
  const name = prompt('请输入自定义角色名称：');
  if (name && name.trim()) {
    // 切换到自定义模式并设置名称
    currentPermRole = name.trim();
    currentPermRoleId = null; // 新角色
    document.querySelectorAll('.perm-role-tab').forEach(t => t.classList.remove('active'));
    
    // 显示自定义输入框
    const customNameDiv = document.getElementById('customRoleName');
    customNameDiv.style.display = 'block';
    document.getElementById('customRoleNameInput').value = name.trim();
    
    // 清空权限
    clearPermCheckboxes();
  }
}

function switchPermRole(role, el) {
  currentPermRole = role;
  document.querySelectorAll('.perm-role-tab').forEach(t => t.classList.remove('active'));
  if (el) el.classList.add('active');

  // 显示/隐藏自定义角色名称输入
  const customNameDiv = document.getElementById('customRoleName');
  const customInput = document.getElementById('customRoleNameInput');
  
  // 查找当前角色的 role_id
  const roleData = Object.values(permRoleOriginalData).find((_, idx) => {
    // 查找匹配的角色
    return false; // 简化处理
  });
  
  // 查找角色ID
  currentPermRoleId = null;
  if (role !== 'custom') {
    const roleMap = {admin: 1, warehouse: 2, picker: 3, guest: 4};
    currentPermRoleId = roleMap[role] || null;
  }

  // 检查是否是自定义角色
  const isCustom = !['admin', 'warehouse', 'picker', 'guest'].includes(role);
  if (isCustom || role === 'custom') {
    customNameDiv.style.display = 'block';
    if (isCustom) {
      customInput.value = role;
      currentPermRoleId = null; // 自定义角色用名称而非ID
    }
  } else {
    customNameDiv.style.display = 'none';
  }

  // 加载该角色的权限
  const perms = permRoleOriginalData[role] || {};
  const permKeys = [
    'material_list_view', 'material_list_checkbox', 'material_list_batch',
    'material_list_sort', 'material_list_column', 'material_list_filter',
    'material_add', 'material_edit', 'material_delete',
    'stock_in', 'stock_out', 'stock_return',
    'admin_logo', 'admin_fields', 'admin_templates', 'admin_thumbnails', 'admin_permissions',
    'log_view', 'user_manage'
  ];

  permKeys.forEach(key => {
    const cb = document.getElementById('perm_' + key);
    if (cb) cb.checked = !!perms[key];
  });
}

function clearPermCheckboxes() {
  const permKeys = [
    'material_list_view', 'material_list_checkbox', 'material_list_batch',
    'material_list_sort', 'material_list_column', 'material_list_filter',
    'material_add', 'material_edit', 'material_delete',
    'stock_in', 'stock_out', 'stock_return',
    'admin_logo', 'admin_fields', 'admin_templates', 'admin_thumbnails', 'admin_permissions',
    'log_view', 'user_manage'
  ];
  permKeys.forEach(key => {
    const cb = document.getElementById('perm_' + key);
    if (cb) cb.checked = false;
  });
}

function resetPermRole() {
  switchPermRole(currentPermRole, document.querySelector('.perm-role-tab.active'));
}

async function savePermRole() {
  const permKeys = [
    'material_list_view', 'material_list_checkbox', 'material_list_batch',
    'material_list_sort', 'material_list_column', 'material_list_filter',
    'material_add', 'material_edit', 'material_delete',
    'stock_in', 'stock_out', 'stock_return',
    'admin_logo', 'admin_fields', 'admin_templates', 'admin_thumbnails', 'admin_permissions',
    'log_view', 'user_manage'
  ];

  const permissions = {};
  permKeys.forEach(key => {
    const cb = document.getElementById('perm_' + key);
    if (cb) permissions[key] = cb.checked;
  });

  let roleName = currentPermRole;
  if (!['admin', 'warehouse', 'picker', 'guest'].includes(currentPermRole)) {
    // 自定义角色
    roleName = document.getElementById('customRoleNameInput').value.trim();
    if (!roleName) return toast('请输入自定义角色名称', 'error');
  }

  // 确定角色ID和API路径
  let roleId = currentPermRoleId;
  let apiUrl, apiMethod;
  
  if (roleId === null) {
    // 新建自定义角色
    const createRes = await api('/api/roles', {
      method: 'POST',
      body: { name: roleName, permissions }
    });
    if (createRes.success) {
      roleId = createRes.role_id;
      toast('角色创建成功');
    } else {
      toast(createRes.error || '创建角色失败', 'error');
      return;
    }
  }
  
  // 更新角色权限
  const res = await api(`/api/roles/${roleId}/permissions`, {
    method: 'PUT',
    body: { permissions }
  });

  if (res.success) {
    toast('保存成功');
    // 刷新列表
    loadRolePermissions();
    // 刷新角色列表
    loadRolesForSelect();
  } else {
    toast(res.error || '保存失败', 'error');
  }
}

// 加载角色列表供用户管理选择
let rolesCache = [];

async function loadRolesForSelect() {
  try {
    const res = await api('/api/roles');
    if (res && Array.isArray(res)) {
      rolesCache = res;
      updateRoleSelectOptions();
    }
  } catch (e) {
    console.error('加载角色列表失败', e);
  }
}

function updateRoleSelectOptions() {
  const select = document.getElementById('newRole');
  if (!select) return;
  
  // 角色名称中文映射
  const roleLabels = {
    'admin': '管理员',
    'warehouse': '库管',
    'picker': '领料员',
    'guest': '访客'
  };
  
  // 动态加载角色列表（包括自定义角色）
  select.innerHTML = rolesCache.map(r => 
    `<option value="${r.name}">${roleLabels[r.name] || r.name}${r.is_builtin ? '' : ' ⭐'}</option>`
  ).join('');
}
