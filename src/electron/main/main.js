
const { ipcMain } = require('electron');
const { getActionToken } = require('../utils/actionSecurity');

const {
  registerMicrophonePermissions,
} = require('../utils/microphoneManager');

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
    const trustedOrigin = 'http://127.0.0.1:8000';

    const isTrusted = (url) => {
      try {
        return new URL(url).origin === trustedOrigin;
      } catch {
        return false;
      }
    };

    session.defaultSession.setPermissionRequestHandler(
      (contents, permission, callback, details) => {
        const allowed =
          permission === 'media' &&
          isTrusted(contents.getURL()) &&
          isTrusted(details.requestingUrl) &&
          details.isMainFrame === true &&
          Array.isArray(details.mediaTypes) &&
          details.mediaTypes.length === 1 &&
          details.mediaTypes[0] === 'audio';

        callback(allowed);
      }
    );

    session.defaultSession.setPermissionCheckHandler(
      (contents, permission, requestingOrigin, details) => {
        return (
          permission === 'media' &&
          !!contents &&
          isTrusted(contents.getURL()) &&
          isTrusted(requestingOrigin) &&
          details.isMainFrame === true &&
          details.mediaType === 'audio'
        );
      }
    );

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

    registerMicrophonePermissions();

    configureMenu();

    registerIPC();

    ipcMain.handle('nova:action-token', event => {
      const frame = event.senderFrame;

      if (
        !frame ||
        frame !== event.sender.mainFrame ||
        new URL(frame.url).origin !== trustedOrigin
      ) {
        throw new Error('Unauthorized action request.');
      }

      return getActionToken();
    });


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
