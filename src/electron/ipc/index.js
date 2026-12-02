const { ipcMain, app } = require('electron');

function registerIPC() {
  ipcMain.handle('nova:ping', (event) => {
    const sender = event.senderFrame;

    if (
      !sender ||
      sender !== event.sender.mainFrame ||
      new URL(sender.url).origin !==
        'http://127.0.0.1:8000'
    ) {
      throw new Error('Unauthorized IPC request');
    }

    return {
      ok: true,
      application: 'NOVA',
      version: app.getVersion(),
      platform: process.platform,
      desktop: true,
    };
  });
}

module.exports = { registerIPC };
