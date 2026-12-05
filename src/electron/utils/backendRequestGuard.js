const { session } = require('electron');
const { getBackendToken } = require('./backendSecurity');

const ORIGIN = 'http://127.0.0.1:8000';

function registerBackendRequestGuard() {
  session.defaultSession.webRequest.onBeforeSendHeaders(
    (details, callback) => {
      const headers = { ...details.requestHeaders };

      for (const key of Object.keys(headers)) {
        if (
          key.toLowerCase() === 'x-nova-backend-token' ||
          key.toLowerCase() === 'x-nova-action-token'
        ) {
          delete headers[key];
        }
      }

      let trusted = false;

      try {
        trusted =
          new URL(details.url).origin === ORIGIN &&
          Boolean(details.webContentsId) &&
          new URL(details.webContents.getURL()).origin === ORIGIN;
      } catch {
        // Allow only the initial desktop navigation below.
      }

      const initialNavigation =
        details.resourceType === 'mainFrame' &&
        details.url === `${ORIGIN}/desktop` &&
        Boolean(details.webContentsId);

      if (trusted || initialNavigation) {
        headers['X-Nova-Backend-Token'] = getBackendToken();
      }

      callback({ requestHeaders: headers });
    }
  );
}

module.exports = { registerBackendRequestGuard };
