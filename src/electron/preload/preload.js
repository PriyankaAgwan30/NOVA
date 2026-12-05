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


// Restricted microphone permission bridge
require('electron').contextBridge.exposeInMainWorld(
  'novaMicrophone',
  Object.freeze({
    requestPermission: () =>
      require('electron').ipcRenderer.invoke(
        'nova:request-microphone'
      ),
  })
);


contextBridge.exposeInMainWorld(
  'novaActions',
  Object.freeze({
    request: (operation, payload) =>
      ipcRenderer.invoke(
        'nova:action-request',
        operation,
        payload
      ),
  })
);
