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


contextBridge.exposeInMainWorld(
  'novaLifecycle',
  Object.freeze({
    onClosureRequest: callback => {
      const listener = (_event, id) => callback(id);

      ipcRenderer.on('nova:closure-request', listener);

      return () => {
        ipcRenderer.removeListener(
          'nova:closure-request',
          listener
        );
      };
    },

    respond: (id, allow) =>
      ipcRenderer.invoke(
        'nova:closure-response',
        id,
        allow
      ),
  })
);
