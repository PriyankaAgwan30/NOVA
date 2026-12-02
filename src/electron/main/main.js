const {
  app,
  BrowserWindow,
  Menu,
  session,
  dialog,
} = require('electron');

const { createWindow } = require('./window');
const { registerIPC } = require('../ipc');

const {
  startBackend,
  stopBackend,
  checkOllama,
} = require('../utils/serviceManager');

const {
  startRuntime,
  stopRuntime,
} = require('../utils/runtimeManager');

app.setName('NOVA');

let ready = false;
let shuttingDown = false;

function configureMenu() {
  const template = [
    {
      label: 'NOVA',
      submenu: [
        { role: 'about' },
        { type: 'separator' },
        { role: 'hide' },
        { role: 'hideOthers' },
        { type: 'separator' },
        { role: 'quit' },
      ],
    },
    {
      label: 'Edit',
      submenu: [
        { role: 'undo' },
        { role: 'redo' },
        { type: 'separator' },
        { role: 'cut' },
        { role: 'copy' },
        { role: 'paste' },
        { role: 'selectAll' },
      ],
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { role: 'resetZoom' },
        { role: 'zoomIn' },
        { role: 'zoomOut' },
        { role: 'togglefullscreen' },
      ],
    },
    {
      label: 'Window',
      submenu: [
        { role: 'minimize' },
        { role: 'zoom' },
        { role: 'close' },
      ],
    },
  ];

  Menu.setApplicationMenu(
    Menu.buildFromTemplate(template)
  );
}

async function initialize() {
  try {
    session.defaultSession
      .setPermissionRequestHandler(
        (_contents, _permission, callback) => {
          callback(false);
        }
      );

    session.defaultSession
      .setPermissionCheckHandler(() => false);

    session.defaultSession.webRequest
      .onBeforeRequest((details, callback) => {
        try {
          const url = new URL(details.url);

          const allowed =
            url.origin ===
              'http://127.0.0.1:8000' ||
            ['data:', 'blob:', 'devtools:']
              .includes(url.protocol);

          callback({
            cancel: !allowed,
          });
        } catch {
          callback({ cancel: true });
        }
      });

    configureMenu();

    registerIPC();

    const ollama = await startRuntime();

    if (shuttingDown) return;

    await startBackend();

    console.log(
      'Local AI runtime:',
      ollama.available
        ? 'Available'
        : 'Unavailable'
    );

    console.log(
      'Local models:',
      ollama.models
    );

    if (shuttingDown) return;

    ready = true;

    createWindow();

    if (!ollama.available) {
      dialog.showMessageBox({
        type: 'warning',
        title: 'Local AI Runtime',
        message: 'Ollama is not running.',
        detail:
          'NOVA has started, but local AI ' +
          'features require the AI runtime.',
      });
    }
  } catch (error) {
    if (shuttingDown) return;

    dialog.showErrorBox(
      'NOVA Startup Error',
      error.message
    );

    app.quit();
  }
}

const gotLock = app.requestSingleInstanceLock();

if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    const win = BrowserWindow.getAllWindows()[0];

    if (win) {
      if (win.isMinimized()) {
        win.restore();
      }

      win.focus();
    }
  });

  app.whenReady().then(initialize);

  app.on('activate', () => {
    if (
      ready &&
      !shuttingDown &&
      BrowserWindow.getAllWindows().length === 0
    ) {
      createWindow();
    }
  });

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
      app.quit();
    }
  });

  app.on('before-quit', event => {
    if (shuttingDown) return;

    event.preventDefault();

    shuttingDown = true;

    Promise.allSettled([
      stopBackend(),
      stopRuntime(),
    ])
      .catch(error => {
        console.error(
          'Backend shutdown error:',
          error.message
        );
      })
      .finally(() => {
        app.quit();
      });
  });
}
