const { ipcMain } = require('electron');

ipcMain.handle('nova:ping', async () => ({ ok: true }));
