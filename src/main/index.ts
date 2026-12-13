// Electron 主进程：BrowserWindow（1600x900，最小 1280x720）、菜单、全屏 F11、单实例锁、安全配置。
import { app, BrowserWindow, Menu, ipcMain, shell } from 'electron';
import { join, resolve } from 'node:path';
import { existsSync, mkdirSync, readFileSync, writeFileSync, readdirSync, unlinkSync } from 'node:fs';

const isDev = !!process.env['VITE_DEV_SERVER_URL'];
// 测试环境可通过 RTS_USER_DATA 把 userData 指向可写目录（避免受限环境下 AppData 权限问题）。
const userDataOverride = process.env['RTS_USER_DATA'];
if (userDataOverride) app.setPath('userData', userDataOverride);
const userData = app.getPath('userData');
const savesDir = join(userData, 'saves');
const settingsPath = join(userData, 'settings.json');
const SAVE_NAME_RE = /^[A-Za-z0-9_-]{1,64}$/;

// 目录创建失败不应阻止应用启动（只读环境下退化为内存存档）。
try { if (!existsSync(savesDir)) mkdirSync(savesDir, { recursive: true }); }
catch (e) { console.warn('无法创建存档目录，存档功能将不可用:', e); }

let mainWindow: BrowserWindow | null = null;
let pendingSettings: Record<string, unknown> | null = null;

/** 单实例锁：第二实例退出并把焦点交给第一实例。 */
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

function savePath(name: string): string { return join(savesDir, `${name}.json`); }

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1600, height: 900, minWidth: 1280, minHeight: 720,
    show: false, backgroundColor: '#0a0e14',
    webPreferences: {
      preload: resolve(__dirname, '../preload/index.js'),
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
    },
  });

  // 自定义菜单（禁用默认菜单）
  const menu = Menu.buildFromTemplate([
    { label: '游戏', submenu: [
      { label: '全屏', accelerator: 'F11', click: () => mainWindow?.setFullScreen(!mainWindow.isFullScreen()) },
      { label: '重新载入', accelerator: 'CmdOrCtrl+R', click: () => mainWindow?.reload() },
      { type: 'separator' },
      { label: '退出', accelerator: 'CmdOrCtrl+Q', click: () => app.quit() },
    ] },
    { label: '视图', submenu: [
      { role: 'toggleDevTools' }, { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' },
    ] },
  ]);
  Menu.setApplicationMenu(menu);

  // 加载渲染进程
  if (isDev && process.env['VITE_DEV_SERVER_URL']) {
    void mainWindow.loadURL(process.env['VITE_DEV_SERVER_URL']);
  } else {
    void mainWindow.loadFile(join(__dirname, '../renderer/index.html'));
  }
  mainWindow.once('ready-to-show', () => mainWindow?.show());

  // F11 全屏（菜单快捷键在部分平台不触发时兜底）
  mainWindow.webContents.on('before-input-event', (_e, input) => {
    if (input.type === 'keyDown' && input.key === 'F11' && mainWindow) {
      mainWindow.setFullScreen(!mainWindow.isFullScreen());
    }
  });
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});

app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });

// 退出前保存设置
app.on('before-quit', () => {
  if (pendingSettings) {
    try { writeFileSync(settingsPath, JSON.stringify(pendingSettings)); } catch { /* ignore */ }
  }
});

// IPC：存档（路径白名单）
ipcMain.handle('save:write', (_e, name: string, data: string) => {
  if (!SAVE_NAME_RE.test(name)) return false;
  try { writeFileSync(savePath(name), data, 'utf8'); return true; } catch { return false; }
});
ipcMain.handle('save:read', (_e, name: string) => {
  if (!SAVE_NAME_RE.test(name)) return null;
  const p = savePath(name);
  if (!existsSync(p)) return null;
  try { return readFileSync(p, 'utf8'); } catch { return null; }
});
ipcMain.handle('save:list', () => {
  try {
    return readdirSync(savesDir).filter((f) => f.endsWith('.json') && SAVE_NAME_RE.test(f.slice(0, -5)))
      .map((f) => f.slice(0, -5));
  } catch { return []; }
});
ipcMain.handle('save:delete', (_e, name: string) => {
  if (!SAVE_NAME_RE.test(name)) return false;
  const p = savePath(name);
  if (!existsSync(p)) return false;
  try { unlinkSync(p); return true; } catch { return false; }
});

// IPC：设置
ipcMain.handle('settings:get', () => {
  if (!existsSync(settingsPath)) return {};
  try { return JSON.parse(readFileSync(settingsPath, 'utf8')) as Record<string, unknown>; }
  catch { return {}; }
});
ipcMain.handle('settings:set', (_e, settings: Record<string, unknown>) => {
  if (!settings || typeof settings !== 'object') return false;
  pendingSettings = settings;
  try { writeFileSync(settingsPath, JSON.stringify(settings)); return true; } catch { return false; }
});

// IPC：应用
ipcMain.handle('app:version', () => app.getVersion());
ipcMain.on('app:quit', () => app.quit());
ipcMain.on('app:open-logs', () => { void shell.openPath(join(userData, 'logs')); });

// 阻止外部导航
app.on('web-contents-created', (_e, contents) => {
  contents.on('will-navigate', (event, url) => {
    if (isDev && url.startsWith('http://localhost')) return;
    event.preventDefault();
  });
  contents.setWindowOpenHandler(() => ({ action: 'deny' }));
});

