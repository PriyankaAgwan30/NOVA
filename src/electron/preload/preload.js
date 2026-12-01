const { contextBridge, ipcRenderer } = require('electron');

const allowedChannels = ['nova:ping'];

contextBridge.exposeInMainWorld('novaApi', {
  ping: () => ipcRenderer.invoke('nova:ping'),
  request: (channel, data) => {
    if (!allowedChannels.includes(channel)) {
      throw new Error(`Channel ${channel} is not allowed`);
    }
    return ipcRenderer.invoke(channel, data);
  },
});
