// WatchForge Desktop — Electron 主进程
// 品牌：STEIXUAN ｜ 内容：https://steixuanhk.com/pages/watch-hub
// 形态：无地址栏 / 无刷新按钮 / 不向用户暴露 URL 的网页封装客户端。

const { app, BrowserWindow, WebContentsView, shell, Menu, screen, clipboard } = require('electron');
const path = require('path');
const fs = require('fs');

// ---------------------------------------------------------------- 配置
const TARGET_URL = 'https://steixuanhk.com/pages/watch-hub';
const APP_TITLE = 'WatchForge';
const BRAND = 'STEIXUAN';
const BAR_HEIGHT = 30; // 底部免责声明条高度(px)
const MIN_W = 360;
const MIN_H = 560;
const DEFAULT_W = 1280;
const DEFAULT_H = 860;

let win = null;
let webView = null;
let barView = null;
let stateFile = null;

// ---------------------------------------------------------------- 窗口状态持久化
function loadState() {
  try {
    return JSON.parse(fs.readFileSync(stateFile, 'utf8')) || {};
  } catch (e) {
    return {};
  }
}

function sanitizeState(s) {
  const out = { width: DEFAULT_W, height: DEFAULT_H };
  if (!s || typeof s !== 'object') return out;
  const w = Math.max(MIN_W, Math.min(8000, parseInt(s.width, 10) || DEFAULT_W));
  const h = Math.max(MIN_H, Math.min(8000, parseInt(s.height, 10) || DEFAULT_H));
  out.width = w;
  out.height = h;
  if (Number.isInteger(s.x) && Number.isInteger(s.y)) {
    try {
      const area = screen.getDisplayMatching({ x: s.x, y: s.y, width: w, height: h }).workArea;
      const inside =
        s.x >= area.x - 40 && s.y >= area.y - 40 &&
        s.x + w <= area.x + area.width + 40 && s.y + h <= area.y + area.height + 40;
      if (inside) { out.x = s.x; out.y = s.y; }
    } catch (e) { /* 屏幕信息不可用时退回默认居中 */ }
  }
  return out;
}

function saveState() {
  if (!win || win.isDestroyed()) return;
  try {
    const b = win.getNormalBounds ? win.getNormalBounds() : win.getBounds();
    const s = {
      width: b.width,
      height: b.height,
      x: b.x,
      y: b.y,
      maximized: win.isMaximized(),
      fullScreen: win.isFullScreen(),
    };
    fs.mkdirSync(path.dirname(stateFile), { recursive: true });
    fs.writeFileSync(stateFile, JSON.stringify(s, null, 2));
  } catch (e) { /* 忽略写入失败，不影响使用 */ }
}

// ---------------------------------------------------------------- 布局
function layout() {
  if (!win || win.isDestroyed() || !webView || !barView) return;
  const { width, height } = win.getContentBounds();
  const webH = Math.max(0, height - BAR_HEIGHT);
  webView.setBounds({ x: 0, y: 0, width, height: webH });
  barView.setBounds({ x: 0, y: webH, width, height: BAR_HEIGHT });
}

// ---------------------------------------------------------------- 精简右键菜单（不含重新加载 / 查看源代码 / 检查）
function attachContextMenu(contents) {
  contents.on('context-menu', (e, params) => {
    e.preventDefault();
    const items = [];
    if (params.isEditable) {
      items.push(
        { role: 'cut', label: '剪切' },
        { role: 'copy', label: '复制' },
        { role: 'paste', label: '粘贴' },
        { type: 'separator' },
        { role: 'selectAll', label: '全选' }
      );
    } else if (params.selectionText && params.selectionText.trim()) {
      items.push(
        { role: 'copy', label: '复制' },
        { type: 'separator' },
        { role: 'selectAll', label: '全选' }
      );
    } else {
      items.push({ role: 'selectAll', label: '全选' });
    }
    if (params.linkURL) {
      items.push({
        label: '复制链接',
        click: () => clipboard.writeText(params.linkURL),
      });
    }
    Menu.buildFromTemplate(items).popup({ window: win });
  });
}

// ---------------------------------------------------------------- 主窗口
function createWindow() {
  const saved = sanitizeState(loadState());
  const SELFTEST = process.env.WATCHFORGE_SELFTEST;

  win = new BrowserWindow({
    title: APP_TITLE,
    width: saved.width,
    height: saved.height,
    x: saved.x,
    y: saved.y,
    minWidth: MIN_W,
    minHeight: MIN_H,
    backgroundColor: '#ffffff', // 启动即白底，不显示任何加载提示
    show: !SELFTEST,            // 正式运行立即显示；自检模式下隐藏窗口
    autoHideMenuBar: true,
    titleBarStyle: 'default',
    icon: process.platform === 'win32'
      ? path.join(__dirname, 'build', 'icon.ico')
      : path.join(__dirname, 'build', 'icon.png'),
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
    },
  });

  win.setTitle(APP_TITLE);
  Menu.setApplicationMenu(null); // 移除菜单栏（无 File/View/刷新入口）

  // ---- 网页内容层
  webView = new WebContentsView({
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false,
      webSecurity: true,
      plugins: true,
      offscreen: !!SELFTEST,
      preload: path.join(__dirname, 'preload.js'),
    },
  });
  win.contentView.addChildView(webView);

  // 去掉 UA 里的 Electron 标记，避免站点降级
  const ua = app.userAgentFallback.replace(/\s?Electron\/[\d.]+/i, '');
  webView.webContents.setUserAgent(ua);

  // ---- 免责声明层（本地 HTML，不改动网页 DOM）
  barView = new WebContentsView({
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      offscreen: !!SELFTEST,
    },
  });
  win.contentView.addChildView(barView);
  barView.webContents.loadFile(path.join(__dirname, 'ui', 'disclaimer.html'));
  barView.webContents.on('will-navigate', (e) => e.preventDefault());
  barView.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));

  // ---- 外部链接 / 新窗口策略
  const openExternalSafely = (url) => {
    try { shell.openExternal(url).catch(() => {}); } catch (e) { /* noop */ }
  };

  webView.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) {
      webView.webContents.loadURL(url); // 站内流程（结账/支付）留在主窗口
    } else if (/^(mailto:|tel:|sms:)/i.test(url)) {
      openExternalSafely(url);
    } else {
      openExternalSafely(url); // 唤起外部 App（支付类 scheme）
    }
    return { action: 'deny' };
  });

  webView.webContents.on('will-navigate', (e, url) => {
    if (!/^https?:/i.test(url) && !url.startsWith('about:')) {
      e.preventDefault();
      openExternalSafely(url);
    }
  });

  // ---- 权限：仅放行剪贴板，拒绝定位/通知/摄像头等
  const ses = webView.webContents.session;
  ses.setPermissionRequestHandler((wc, permission, cb) => {
    if (permission === 'clipboard-sanitized-write' || permission === 'clipboard-read') return cb(true);
    return cb(false);
  });
  ses.setPermissionCheckHandler(() => false);

  // ---- 禁用开发者工具，避免暴露 URL
  webView.webContents.on('before-input-event', (e, input) => {
    const key = (input.key || '').toLowerCase();
    const mod = input.control || input.meta;
    if ((mod && input.shift && (key === 'i' || key === 'j' || key === 'c')) ||
        key === 'f12') {
      e.preventDefault();
    }
  });

  attachContextMenu(webView.webContents);
  webView.webContents.on('page-title-updated', (e) => {
    e.preventDefault();
    if (win && !win.isDestroyed()) win.setTitle(APP_TITLE);
  });

  // ---- 加载目标页面（启动即加载，无 loading 遮罩）
  webView.webContents.loadURL(TARGET_URL, { userAgent: ua });

  layout();
  win.on('resize', layout);
  win.on('enter-full-screen', layout);
  win.on('leave-full-screen', layout);
  win.on('close', saveState);
  win.on('closed', () => { win = null; webView = null; barView = null; });

  if (saved.maximized) win.maximize();
  if (saved.fullScreen) win.setFullScreen(true);

  // ---- 自检模式：仅当设置 WATCHFORGE_SELFTEST=<目录> 时生效，正式包不受影响
  if (SELFTEST) {
    const shots = {};
    const grab = (name, image) => {
      if (!shots[name] && image && !image.isEmpty()) shots[name] = image.toPNG();
    };
    try {
      webView.webContents.setFrameRate(10);
      barView.webContents.setFrameRate(10);
      webView.webContents.startPainting();
      barView.webContents.startPainting();
    } catch (e) { /* 旧版本无 offscreen 接口时跳过 */ }
    webView.webContents.on('paint', (e, dirty, image) => grab('web.png', image));
    barView.webContents.on('paint', (e, dirty, image) => grab('bar.png', image));

    let done = false;
    const run = async () => {
      if (done) return;
      done = true;
      await new Promise((r) => setTimeout(r, 5000));
      try {
        fs.mkdirSync(SELFTEST, { recursive: true });
        const pageInfo = await webView.webContents.executeJavaScript(`(() => {
          const q = (s) => document.querySelector(s);
          return {
            title: document.title,
            h1: q('h1') ? q('h1').innerText.trim().slice(0, 80) : null,
            bodyTextLength: document.body ? document.body.innerText.length : 0,
            forms: document.forms.length,
            interactiveCount: document.querySelectorAll('input,select,textarea,button,a[href]').length,
            hasViewportMeta: !!q('meta[name=viewport]'),
            images: document.images.length,
            sample: document.body ? document.body.innerText.replace(/\\s+/g,' ').slice(0, 260) : ''
          };
        })()`);
        const barText = await barView.webContents.executeJavaScript('document.body.innerText.trim()');
        for (const [name, buf] of Object.entries(shots)) {
          fs.writeFileSync(path.join(SELFTEST, name), buf);
        }
        const info = {
          windowTitle: win.getTitle(),
          contentBounds: win.getContentBounds(),
          pageUrl: webView.webContents.getURL(),
          barHeight: BAR_HEIGHT,
          barText,
          pageInfo,
          shots: Object.keys(shots),
        };
        fs.writeFileSync(path.join(SELFTEST, 'info.json'), JSON.stringify(info, null, 2));
        console.log('SELFTEST_OK ' + JSON.stringify(info));
      } catch (e) {
        console.error('SELFTEST_ERR ' + e.message);
      }
      setTimeout(() => app.quit(), 500);
    };
    webView.webContents.once('did-finish-load', run);
    webView.webContents.on('did-fail-load', (e, code, desc, url) => {
      console.error('LOAD_FAIL ' + code + ' ' + desc + ' ' + url);
    });
    setTimeout(run, 45000);
  }
}

// ---------------------------------------------------------------- 单实例
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (win && !win.isDestroyed()) {
      if (win.isMinimized()) win.restore();
      win.focus();
    }
  });

  app.whenReady().then(() => {
    stateFile = path.join(app.getPath('userData'), 'window-state.json');
    createWindow();

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) createWindow();
    });
  });

  app.on('window-all-closed', () => {
    saveState();
    if (process.platform !== 'darwin') app.quit();
  });

  app.on('before-quit', saveState);
}
