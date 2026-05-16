const { contextBridge, ipcRenderer, webUtils } = require('electron');
const fs = require('fs');
const path = require('path');

contextBridge.exposeInMainWorld('api', {
  // Electron 32+ removed File.path — use webUtils.getPathForFile to recover the absolute path.
  getFilePath: (file) => {
    try {
      return webUtils.getPathForFile(file);
    } catch (e) {
      return '';
    }
  },
  send: (channel, data) => {
    const validChannels = [
      'user-message', 'stop-speaking', 'trigger-listen',
      'minimize-window', 'maximize-window', 'close-window', 
      'drag-file', 'change-model', 'trigger-transcribe'
    ];
    if (validChannels.includes(channel)) {
      ipcRenderer.send(channel, data);
    }
  },
  on: (channel, func) => {
    const validChannels = ['status', 'shortcut-listen', 'reply', 'reply-chunk', 'reply-end', 'transcript'];
    if (validChannels.includes(channel)) {
      // Strip event as it includes `sender`
      ipcRenderer.on(channel, (event, ...args) => func(...args));
    }
  },
  readMemJSON: (filename) => {
    if (path.basename(filename) !== filename || filename.includes('\0')) return null;
    const memPath = path.join(__dirname, 'memory', filename);
    try {
      if (fs.existsSync(memPath)) {
        return JSON.parse(fs.readFileSync(memPath, 'utf8'));
      }
    } catch (e) {}
    return null;
  },
  writeMemJSON: (filename, data) => {
    if (path.basename(filename) !== filename || filename.includes('\0')) return;
    const memPath = path.join(__dirname, 'memory', filename);
    try {
      fs.mkdirSync(path.join(__dirname, 'memory'), { recursive: true });
      fs.writeFileSync(memPath, JSON.stringify(data, null, 2), 'utf8');
    } catch (e) {}
  },
  listConvFiles: () => {
    const convDir = path.join(__dirname, 'memory', 'conversations');
    try {
      if (!fs.existsSync(convDir)) return [];
      return fs.readdirSync(convDir).filter(f => f.endsWith('.json')).sort().reverse();
    } catch(e) { return []; }
  },
  readConvFile: (filename) => {
    if (path.basename(filename) !== filename || filename.includes('\0')) return null;
    const convPath = path.join(__dirname, 'memory', 'conversations', filename);
    try {
      if (fs.existsSync(convPath)) return JSON.parse(fs.readFileSync(convPath, 'utf8'));
    } catch(e) {}
    return null;
  },
  deleteConvFile: (filename) => {
    if (path.basename(filename) !== filename || filename.includes('\0')) return;
    const convPath = path.join(__dirname, 'memory', 'conversations', filename);
    try { fs.unlinkSync(convPath); } catch(e) {}
  },
  exportChat: (filename, content) => {
    try {
      const dest = path.join(__dirname, 'generated_files', filename);
      fs.mkdirSync(path.dirname(dest), { recursive: true });
      fs.writeFileSync(dest, content, 'utf8');
      return dest;
    } catch (e) {
      throw e;
    }
  }
});
