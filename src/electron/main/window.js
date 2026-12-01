const { BrowserWindow } = require('electron');

function createWindow(options = {}) {
  return new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: require('path').join(__dirname, '../preload/preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
    ...options,
  });
}

module.exports = { createWindow };
