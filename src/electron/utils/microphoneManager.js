const {
  app,
  dialog,
  ipcMain,
  session,
  shell,
  systemPreferences,
} = require('electron');

const fs = require('node:fs');
const path = require('node:path');

const TRUSTED_ORIGIN = 'http://127.0.0.1:8000';

let permissionGranted = false;
let requestInProgress = false;

function isTrusted(url) {
  try {
    return new URL(url).origin === TRUSTED_ORIGIN;
  } catch {
    return false;
  }
}

function preferencePath() {
  return path.join(
    app.getPath('userData'),
    'microphone-permission.json'
  );
}

function loadPreference() {
  try {
    const data = JSON.parse(
      fs.readFileSync(preferencePath(), 'utf8')
    );

    return data.allowed === true;
  } catch {
    return false;
  }
}

function savePreference(allowed) {
  fs.mkdirSync(app.getPath('userData'), {
    recursive: true,
    mode: 0o700,
  });

  fs.writeFileSync(
    preferencePath(),
    JSON.stringify({ allowed }, null, 2),
    { mode: 0o600 }
  );

  permissionGranted = allowed;
}

function getSystemStatus() {
  if (process.platform === 'darwin') {
    return systemPreferences.getMediaAccessStatus(
      'microphone'
    );
  }

  return 'unknown';
}

async function requestMicrophone() {
  if (requestInProgress) {
    return {
      allowed: false,
      reason: 'request-in-progress',
    };
  }

  requestInProgress = true;

  try {
    const status = getSystemStatus();

    if (
      permissionGranted &&
      (status === 'granted' ||
        process.platform !== 'darwin')
    ) {
      return { allowed: true };
    }

    const result = await dialog.showMessageBox({
      type: 'question',
      title: 'NOVA Microphone Permission',
      message: 'Allow NOVA to access your microphone?',
      detail:
        'NOVA uses your microphone for local speech recognition. ' +
        'Your voice is processed on your device. ' +
        'No internet connection is required.',
      buttons: ["Don't Allow", 'Allow'],
      defaultId: 1,
      cancelId: 0,
      noLink: true,
    });

    if (result.response !== 1) {
      savePreference(false);

      return {
        allowed: false,
        reason: 'user-denied',
      };
    }

    if (process.platform === 'darwin') {
      let systemStatus = getSystemStatus();

      if (systemStatus === 'not-determined') {
        await systemPreferences.askForMediaAccess(
          'microphone'
        );

        systemStatus = getSystemStatus();
      }

      if (systemStatus !== 'granted') {
        savePreference(false);

        const settingsResult =
          await dialog.showMessageBox({
            type: 'warning',
            title: 'Microphone Access Required',
            message:
              'macOS has not granted microphone access.',
            detail:
              'Open System Settings, select Privacy & Security, ' +
              'then Microphone, and enable access for NOVA or Electron.',
            buttons: ['Cancel', 'Open System Settings'],
            defaultId: 1,
            cancelId: 0,
          });

        if (settingsResult.response === 1) {
          await shell.openExternal(
            'x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone'
          );
        }

        return {
          allowed: false,
          reason: 'system-denied',
        };
      }
    }

    savePreference(true);

    return { allowed: true };

  } finally {
    requestInProgress = false;
  }
}

function registerMicrophonePermissions() {
  permissionGranted = loadPreference();

  session.defaultSession.setPermissionRequestHandler(
    (contents, permission, callback, details) => {
      const allowed =
        permissionGranted &&
        permission === 'media' &&
        !!contents &&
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
        permissionGranted &&
        permission === 'media' &&
        !!contents &&
        isTrusted(contents.getURL()) &&
        isTrusted(requestingOrigin) &&
        details.isMainFrame === true &&
        details.mediaType === 'audio'
      );
    }
  );

  ipcMain.handle(
    'nova:request-microphone',
    async (event) => {
      const frame = event.senderFrame;

      if (
        !frame ||
        frame !== event.sender.mainFrame ||
        !isTrusted(frame.url)
      ) {
        return {
          allowed: false,
          reason: 'untrusted-origin',
        };
      }

      return requestMicrophone();
    }
  );
}

module.exports = {
  registerMicrophonePermissions,
};
