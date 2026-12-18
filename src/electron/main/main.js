const {
  requestClosure,
  registerClosureIPC,
  isClosureApproved,
  resetClosureApproval,
} = require('../utils/closureManager');

const { openVault, closeVault } = require('../utils/vaultManager');
const { migrateVaultData } = require('../utils/vaultMigration');

const { registerBackendRequestGuard } = require('../utils/backendRequestGuard');
const { registerActionGateway } = require('../utils/actionGateway');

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

if (app.isPackaged) {
  const path = require('path');
  const fs = require('fs');

  const userDataDir = path.join(
    app.getPath('appData'),
    'Nova-Desktop'
  );

  fs.mkdirSync(userDataDir, {
    recursive: true,
    mode: 0o700,
  });

  const info = fs.lstatSync(userDataDir);

  if (
    !info.isDirectory() ||
    info.isSymbolicLink() ||
    info.uid !== process.getuid()
  ) {
    throw new Error('Invalid packaged application storage.');
  }

  fs.chmodSync(userDataDir, 0o700);

  app.setPath('userData', userDataDir);
}

let ready = false;
let shuttingDown = false;
let shutdownComplete = false;
let startupPromise = null;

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
            ['data:', 'blob:']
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
    registerClosureIPC();

    registerActionGateway();
    registerBackendRequestGuard();


    const storage = await openVault();

    if (shuttingDown) return;

    migrateVaultData(storage.legacyDir, storage.dataDir);

    if (shuttingDown) return;

    const ollama = await startRuntime();

    if (shuttingDown) return;

    await startBackend(storage);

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

// Route terminal interruption through secure shutdown.
process.on('SIGINT', () => {
  app.quit();
});

process.on('SIGTERM', () => {
  app.quit();
});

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

  app.whenReady().then(() => {
    if (!shuttingDown) {
      startupPromise = initialize();
    }
  });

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
    if (shutdownComplete) return;

    event.preventDefault();

    if (shuttingDown) return;

    const win = BrowserWindow.getAllWindows()[0];

    if (win && !isClosureApproved()) {
      requestClosure(win);
      return;
    }

    shuttingDown = true;

    (async () => {
      if (startupPromise) {
        await startupPromise;
      }

      console.log('[NOVA Shutdown] Started.');

      await stopBackend();
      console.log('[NOVA Shutdown] Backend stopped.');

      await stopRuntime();
      console.log('[NOVA Shutdown] Runtime stopped.');

      await closeVault();
      console.log('[NOVA Shutdown] Vault closure confirmed.');
    })()
      .then(() => {
        shutdownComplete = true;
        console.log('[NOVA Shutdown] Completed.');
        app.quit();
      })
      .catch(error => {
        console.error(
          '[NOVA Shutdown] Failed:',
          error.message
        );

        resetClosureApproval();
        shuttingDown = false;
        ready = false;

        dialog.showErrorBox(
          'NOVA Secure Shutdown',
          'Encrypted storage could not be closed. ' +
          'Close any files opened from the vault and retry quitting.'
        );
      });
  });
}
