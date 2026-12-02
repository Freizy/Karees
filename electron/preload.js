const { contextBridge } = require('electron');

// Minimal preload - context isolation stays on, no Node in renderer.
contextBridge.exposeInMainWorld('kareesDesktop', {
  version: '0.1.0',
});
