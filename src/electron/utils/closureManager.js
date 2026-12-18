const { app, ipcMain, dialog } = require('electron');
const { randomUUID } = require('crypto');

let pending = null;
let approved = false;

function resetClosureApproval() {
  approved = false;
}

function isClosureApproved() {
  return approved;
}

function requestClosure(win) {
  if (approved || pending) return;

  if (!win || win.isDestroyed()) return;

  if (
    win.webContents.isDestroyed() ||
    win.webContents.isLoadingMainFrame()
  ) {
    dialog.showErrorBox(
      'NOVA',
      'Please wait for NOVA to finish loading before quitting.'
    );
    return;
  }

  const id = randomUUID();

  pending = {
    id,
    contents: win.webContents,
    timer: null,
  };

  pending.timer = setTimeout(() => {
    pending = null;

    dialog.showErrorBox(
      'NOVA',
      'The closure request expired. Please retry quitting.'
    );
  }, 300000);

  win.webContents.send('nova:closure-request', id);
}

function registerClosureIPC() {
  ipcMain.handle(
    'nova:closure-response',
    (event, id, allow) => {
      const sender = event.senderFrame;

      if (
        !pending ||
        event.sender !== pending.contents ||
        !sender ||
        sender !== event.sender.mainFrame ||
        sender.url !== 'http://127.0.0.1:8000/desktop' ||
        id !== pending.id ||
        typeof allow !== 'boolean'
      ) {
        return false;
      }

      clearTimeout(pending.timer);
      pending = null;

      if (allow) {
        approved = true;
        setImmediate(() => app.quit());
      }

      return true;
    }
  );
}

module.exports = {
  requestClosure,
  registerClosureIPC,
  isClosureApproved,
  resetClosureApproval,
};
