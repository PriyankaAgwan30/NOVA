const { BrowserWindow, app } = require('electron');
const {
  isClosureApproved,
} = require('../utils/closureManager');
const path = require('path');

const FRONTEND_URL = 'http://127.0.0.1:8000/desktop';

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 900,
    minHeight: 600,
    title: 'NOVA - Local AI Assistant',
    backgroundColor: '#111827',
    show: false,
    center: true,
    webPreferences: {
      preload: path.join(
        __dirname,
        '../preload/preload.js'
      ),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      devTools: false,
      webSecurity: true,
      allowRunningInsecureContent: false,
      webviewTag: false,
    },
  });

  win.webContents.setWindowOpenHandler(() => ({
    action: 'deny',
  }));

  win.webContents.on('will-navigate', event => {
    event.preventDefault();
  });

  win.webContents.on('will-redirect', event => {
    event.preventDefault();
  });

  win.on('close', event => {
    if (!isClosureApproved()) {
      event.preventDefault();
      app.quit();
    }
  });

  win.webContents.on('before-input-event', (event, input) => {
    if (
      input.type === 'keyDown' &&
      (
        ((input.meta || input.control) &&
          input.key.toLowerCase() === 'r') ||
        input.key === 'F5'
      )
    ) {
      event.preventDefault();
    }
  });

  win.once('ready-to-show', () => {
    win.show();
  });

  win.loadURL(FRONTEND_URL).catch((error) => {
    console.error(
      'Unable to load NOVA frontend:',
      error.message
    );
    win.show();
  });

  return win;
}

module.exports = { createWindow };
