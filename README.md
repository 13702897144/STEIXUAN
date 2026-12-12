# WatchForge — STEIXUAN 网页封装客户端

软件名称：**WatchForge**　品牌归属：**STEIXUAN**
内容来源：<https://steixuanhk.com/pages/watch-hub>

---

## 交付清单

| 平台 | 状态 | 产物 |
|---|---|---|
| Windows | ✅ 已打包并实测 | `dist/windows/WatchForge-Setup-1.0.0-x64.exe`（安装包）<br>`dist/windows/WatchForge-1.0.0-portable.exe`（免安装便携版） |
| Android | ✅ 已打包并校验 | `dist/android/WatchForge-1.0.0-release.apk` |
| macOS | ⚠️ 工程就绪，需在 Mac 上构建 | `desktop/`（同一套 Electron 工程）+ `scripts/build-mac.sh` |
| iOS | ⚠️ 工程就绪，需在 Mac + Xcode 上构建 | `ios/WatchForge.xcodeproj` + `scripts/build-ios.sh` |
| iOS / Android 免安装兜底 | ✅ 已备好，按需上线 | `pwa/`（PWA，Safari/Chrome 添加到主屏幕） |

> macOS 的 `.dmg`/`.app` 与 iOS 的 `.ipa` 只能由 macOS 原生工具链产出，Windows 无法交叉构建，
> 因此这两项交付的是**完整可编译工程 + 一键构建脚本**，构建动作在本机未执行。

---

## 统一规格（四端一致）

- **标题**：窗口标题 / 应用名 / 启动图标名称统一为 `WatchForge`
- **启动图标**：STEIXUAN 品牌图标（手表 + 字标），各平台按规范生成
  （Windows 多尺寸 ICO、macOS 圆角 ICNS、iOS 无 alpha 1024、Android 自适应图标 + 5 档 mipmap）
- **无浏览器 UI**：不显示地址栏、刷新按钮、菜单栏、缩放按钮；不向用户展示网页 URL
- **保留网页全部交互**：选配 / 预览 / 表单提交 / 结账跳转均原样保留，未向网页注入任何脚本
- **启动即加载**：无 loading 动画、无进度条，窗口白底直接呈现页面
- **窗口尺寸**：桌面端记忆窗口位置与大小（`userData/window-state.json`），最小 360×560；
  移动端全屏自适应，旋转不重建 Activity
- **底部免责声明**：独立原生层渲染，不改动网页 DOM
  > Content powered by STEIXUAN. All products and pricing subject to official website terms

---

## 目录结构

```
watchforge/
├── desktop/            Electron 工程（Windows + macOS 共用）
│   ├── main.js         主进程：窗口 / WebContentsView / 状态持久化 / 外部链接策略
│   ├── preload.js      预加载（空实现，不注入网页）
│   ├── ui/disclaimer.html  底部免责声明条
│   └── build/          icon.ico / icon.icns / icon.png
├── android/            原生 Gradle 工程（WebView）
│   ├── app/src/main/java/com/steixuan/watchforge/MainActivity.java
│   └── keystore/       发布签名密钥（口令见 app/build.gradle）
├── ios/                Xcode 工程（Swift + WKWebView）
│   ├── WatchForge/ViewController.swift
│   └── WatchForge.xcodeproj
├── pwa/                免安装兜底（manifest + service worker）
├── shared/icons/       全平台图标源产物
├── scripts/            build-win.sh / build-mac.sh / build-android.sh / build-ios.sh
├── tools/make_icons.py 图标生成器
└── dist/               产物目录
```

---

## 构建

### Windows（已在本机验证）
```bash
bash scripts/build-win.sh
```

### Android（已在本机验证）
```bash
bash scripts/build-android.sh
# 依赖：JDK 17、Android SDK（platforms;android-34 / build-tools;34.0.0）、Gradle 8.7
```

### macOS（需在 Mac 上执行）
```bash
bash scripts/build-mac.sh
# 产出 WatchForge-1.0.0-x64.dmg / arm64.dmg
# 上架前需配置 Apple Developer 签名（package.json → build.mac.identity）
```

### iOS（需在 Mac + Xcode 上执行）
```bash
# 1. 用 Xcode 打开 ios/WatchForge.xcodeproj，在 Signing & Capabilities 选择 Team
# 2. 修改 ios/ExportOptions.plist 中的 teamID
bash scripts/build-ios.sh
```

---

## 客户端自检模式

设置环境变量后启动，可自动抓取渲染结果与页面信息并退出（正式包不受影响）：

```bash
cd desktop
env -u ELECTRON_RUN_AS_NODE WATCHFORGE_SELFTEST="<输出目录>" \
  ./node_modules/electron/dist/electron.exe .
```

输出 `web.png`（网页层截图）、`bar.png`（免责声明层截图）、`info.json`（窗口标题 / 页面 URL / DOM 统计）。

---

## 重要说明：页面访问密码锁

目标页面 `watch-hub` 带有站点自定义的密码锁（主题组件 `wh-lock`，非 Shopify 店铺密码）：

- 首次打开显示「私人專區 — 請輸入密碼，或以電郵申請進入」
- 密码在前端用 SHA-256 校验，**解锁状态保存在 `sessionStorage`**
- `sessionStorage` 为会话级：**每次重新启动客户端都需要重新输入密码**（与浏览器行为一致）

这是站点的访问控制，客户端未做任何绕过。若希望客户端长期保持解锁，需要由站点方调整页面逻辑
（例如改用 `localStorage` 或长效 Cookie），客户端无需改动即可生效。

---

## 其他说明

- 目标站点响应头含 `X-Frame-Options: DENY` 与 CSP `frame-ancestors 'none'`，**iframe 套壳不可行**，
  因此四端均采用原生 WebView 直接加载该 URL
- 结账 / 支付跳转（Shop Pay、第三方支付 App）留在客户端内；`mailto:`、`tel:` 与非 http(s) scheme 交给系统处理
- 客户端禁用开发者工具快捷键与"查看源代码"右键项，避免暴露 URL
- Windows 安装包未做代码签名，首次运行可能出现 SmartScreen 提示
- Android 签名密钥为自签名（`android/keystore/watchforge-release.jks`，口令 `watchforge`），
  正式上架 Google Play 请替换为自有密钥
