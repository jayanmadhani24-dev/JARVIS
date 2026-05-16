const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  send: (channel, data) => {
    const valid = ['stop-speaking', 'expand-to-full', 'hide-overlay', 'trigger-transcribe'];
    if (valid.includes(channel)) ipcRenderer.send(channel, data);
  },
  on: (channel, func) => {
    const valid = ['status', 'reply', 'reply-chunk', 'reply-end', 'show-overlay'];
    if (valid.includes(channel)) ipcRenderer.on(channel, (_, ...args) => func(...args));
  }
});
