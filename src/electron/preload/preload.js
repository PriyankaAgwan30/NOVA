const {
  contextBridge,
  ipcRenderer,
} = require('electron');

contextBridge.exposeInMainWorld(
  'novaApi',
  Object.freeze({
    isDesktop: true,
    ping: () => ipcRenderer.invoke('nova:ping'),
  })
);
