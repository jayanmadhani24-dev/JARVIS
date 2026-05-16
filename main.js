const {
  app, BrowserWindow, globalShortcut, Tray, Menu,
  ipcMain, screen, nativeImage, session, Notification
} = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

const STATE_FILE = path.join(app.getPath('userData'), '.window-state.json');
let win = null;
let overlayWin = null;
let tray = null;
let pythonProcess = null;
let stdoutBuffer = '';

const OVERLAY_SHOW_STATES = new Set(['active', 'listening', 'thinking', 'speaking']);

// ── Window State ──────────────────────────────────────────────────────────────

function loadWindowState() {
  try {
    const raw = fs.readFileSync(STATE_FILE, 'utf8');
    const state = JSON.parse(raw);
    const displays = screen.getAllDisplays();
    const valid = displays.some(d =>
      state.x >= d.bounds.x && state.x < d.bounds.x + d.bounds.width &&
      state.y >= d.bounds.y && state.y < d.bounds.y + d.bounds.height
    );
    if (valid) return state;
  } catch (_) {}
  const p = screen.getPrimaryDisplay();
  return { x: p.bounds.width - 440, y: p.bounds.height - 700, width: 420, height: 660 };
}

function saveWindowState() {
  if (!win) return;
  const [x, y] = win.getPosition();
  const [width, height] = win.getSize();
  try { fs.writeFileSync(STATE_FILE, JSON.stringify({ x, y, width, height }), 'utf8'); } catch (_) {}
}

// ── Python Backend ────────────────────────────────────────────────────────────

function startPython() {
  const scriptPath = path.join(__dirname, 'aria_server.py');
  if (!fs.existsSync(scriptPath)) { console.error('aria_server.py not found'); return; }

  const venvPython = path.join(__dirname, 'venv', 'Scripts', 'python.exe');
  const pythonExe = fs.existsSync(venvPython) ? venvPython : 'python';
  pythonProcess = spawn(pythonExe, [scriptPath], {
    cwd: __dirname,
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  pythonProcess.stdout.on('data', (data) => {
    stdoutBuffer += data.toString('utf8');
    const lines = stdoutBuffer.split('\n');
    stdoutBuffer = lines.pop();
    for (const line of lines) {
      const t = line.trim();
      if (!t) continue;
      if (t.startsWith('__status__:')) {
        const state = t.slice('__status__:'.length);
        win?.webContents.send('status', state);
        overlayWin?.webContents.send('status', state);
        if (OVERLAY_SHOW_STATES.has(state) && !overlayWin?.isVisible()) {
          overlayWin?.webContents.send('show-overlay');
          overlayWin?.show();
        }
      } else if (t.startsWith('__chunk__:')) {
        const chunk = t.slice('__chunk__:'.length).replace(/\x01/g, '\n');
        win?.webContents.send('reply-chunk', chunk);
        overlayWin?.webContents.send('reply-chunk', chunk);
      } else if (t === '__chunk_end__') {
        win?.webContents.send('reply-end');
        overlayWin?.webContents.send('reply-end');
      } else if (t.startsWith('__notify__:')) {
        const payload = t.slice('__notify__:'.length);
        const sepIdx = payload.indexOf('|');
        const title = sepIdx > 0 ? payload.slice(0, sepIdx) : 'JARVIS';
        const body  = sepIdx > 0 ? payload.slice(sepIdx + 1) : payload;
        try {
          if (Notification.isSupported()) {
            const n = new Notification({ title, body, icon: loadIcon(), silent: false });
            n.on('click', () => { win?.show(); win?.focus(); overlayWin?.show(); });
            n.show();
          }
        } catch (e) { console.error('Notification failed:', e); }
      } else if (t.startsWith('__transcript__:')) {
        win?.webContents.send('transcript', t.slice('__transcript__:'.length));
      } else if (t.startsWith('__reply__:')) {
        const reply = t.slice('__reply__:'.length).replace(/\x01/g, '\n');
        win?.webContents.send('reply', reply);
        overlayWin?.webContents.send('reply', reply);
      } else {
        win?.webContents.send('reply', t);
        overlayWin?.webContents.send('reply', t);
      }
    }
  });

  pythonProcess.stderr.on('data', d => console.error('[Python]', d.toString('utf8').trim()));
  pythonProcess.on('close', code => {
    console.log(`Python exited (${code}), restarting in 3s…`);
    setTimeout(() => startPython(), 3000);
  });
}

function sendToPython(msg) {
  if (pythonProcess?.stdin?.writable) pythonProcess.stdin.write(msg + '\n');
}

// ── Main Window ───────────────────────────────────────────────────────────────

function loadIcon() {
  const icoPath = path.join(__dirname, 'icon.ico');
  const pngPath = path.join(__dirname, 'icon.png');
  if (fs.existsSync(icoPath)) return nativeImage.createFromPath(icoPath);
  if (fs.existsSync(pngPath)) return nativeImage.createFromPath(pngPath);
  return nativeImage.createEmpty();
}

function createWindow() {
  const state = loadWindowState();
  win = new BrowserWindow({
    x: state.x, y: state.y,
    width: state.width || 420,
    height: state.height || 660,
    minWidth: 360, minHeight: 520,
    frame: false,
    transparent: false,
    backgroundColor: '#0e0e11',
    resizable: true,
    webPreferences: { 
      nodeIntegration: false, 
      contextIsolation: true,
      sandbox: false,
      preload: path.join(__dirname, 'preload.js')
    },
    icon: loadIcon(),
  });

  win.loadFile('index.html');
  win.on('moved',   saveWindowState);
  win.on('resized', saveWindowState);
  win.on('close',   () => { saveWindowState(); pythonProcess?.kill(); overlayWin?.destroy(); });
}

// ── Overlay Window ────────────────────────────────────────────────────────────

function createOverlayWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  overlayWin = new BrowserWindow({
    width: 420,
    height: 180,
    x: width - 440,
    y: height - 200,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    movable: true,
    show: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: false,
      preload: path.join(__dirname, 'overlay_preload.js'),
    },
  });
  overlayWin.loadFile('overlay.html');
  overlayWin.setAlwaysOnTop(true, 'pop-up-menu');
  overlayWin.on('close', e => { e.preventDefault(); overlayWin.hide(); });
}

// ── Tray ──────────────────────────────────────────────────────────────────────

function createTray() {
  const icon = loadIcon().isEmpty()
    ? nativeImage.createEmpty()
    : loadIcon().resize({ width: 16, height: 16 });

  tray = new Tray(icon);
  tray.setToolTip('JARVIS — Ctrl+Space to toggle · Ctrl+J to listen');

  const p = screen.getPrimaryDisplay();
  const { width: sw, height: sh } = p.workAreaSize;

  const menu = Menu.buildFromTemplate([
    { label: 'Show / Hide',  click: () => win?.isVisible() ? win.hide() : win?.show() },
    { label: 'Activate Listening (Ctrl+J)', click: () => activateListen() },
    { type: 'separator' },
    { label: 'Snap: Top-Left',     click: () => win?.setPosition(10, 10) },
    { label: 'Snap: Top-Right',    click: () => win?.setPosition(sw - 430, 10) },
    { label: 'Snap: Bottom-Left',  click: () => win?.setPosition(10, sh - 670) },
    { label: 'Snap: Bottom-Right', click: () => win?.setPosition(sw - 430, sh - 670) },
    { type: 'separator' },
    { label: 'Quit JARVIS', click: () => app.quit() },
  ]);

  tray.setContextMenu(menu);
  tray.on('double-click', () => win?.isVisible() ? win.hide() : win?.show());
}

// ── Ctrl+J: activate listening ────────────────────────────────────────────────

function activateListen() {
  // Overlay-first: just trigger Python listen — the overlay shows itself on the next status event.
  sendToPython('__listen__');
  // If the full window is open, focus its input too (no-op when hidden)
  if (win?.isVisible()) win.webContents.send('shortcut-listen');
}

// ── IPC ───────────────────────────────────────────────────────────────────────

ipcMain.on('user-message',    (_, msg) => sendToPython(msg));
ipcMain.on('stop-speaking',   ()        => sendToPython('__stop__'));
ipcMain.on('trigger-listen',  ()        => activateListen());
ipcMain.on('minimize-window', ()        => win?.minimize());
ipcMain.on('maximize-window', ()        => win?.isMaximized() ? win.unmaximize() : win?.maximize());
ipcMain.on('close-window',    ()        => win?.close());
ipcMain.on('drag-file',        (_, fp) => sendToPython(`__file__:${fp}`));
ipcMain.on('trigger-transcribe', ()    => sendToPython('__transcribe__'));
ipcMain.on('expand-to-full',    ()    => { win?.show(); win?.focus(); });
ipcMain.on('hide-overlay',      ()    => overlayWin?.hide());

// ── App Lifecycle ─────────────────────────────────────────────────────────────

app.whenReady().then(() => {
  // Allow microphone access for Web Speech API
  session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
    callback(permission === 'media');
  });

  createWindow();
  createOverlayWindow();
  createTray();
  startPython();

  // Alt+A — toggle window visibility and focus input (Spotlight style)
  globalShortcut.register('Alt+A', () => {
    if (win?.isVisible() && win?.isFocused()) {
      win.hide();
    } else {
      win?.show();
      win?.focus();
      win?.webContents.send('shortcut-listen');
    }
  });

  // Ctrl+J — activate listening directly (bypasses wake word)
  globalShortcut.register('CommandOrControl+J', () => activateListen());
});

app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('will-quit', () => { globalShortcut.unregisterAll(); pythonProcess?.kill(); });
