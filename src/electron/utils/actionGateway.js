const { getBackendToken } = require('./backendSecurity');
const { ipcMain, dialog, BrowserWindow } = require('electron');
const { getActionToken } = require('./actionSecurity');

const BASE_URL = 'http://127.0.0.1:8000';
const pending = new Map();
const confirming = new Set();

async function request(path, method, data) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    redirect: 'error',
    signal: AbortSignal.timeout(150000),
    headers: {
      'Content-Type': 'application/json',
      'X-Nova-Action-Token': getActionToken(),
      'X-Nova-Backend-Token': getBackendToken(),
    },
    ...(data === undefined
      ? {}
      : { body: JSON.stringify(data) }),
  });

  if (!response.ok) {
    throw new Error(`Action request failed (${response.status}).`);
  }

  return response.json();
}

function registerActionGateway() {
  ipcMain.handle(
    'nova:action-request',
    async (event, operation, payload) => {
      const frame = event.senderFrame;

      if (
        !frame ||
        frame !== event.sender.mainFrame ||
        new URL(frame.url).origin !== BASE_URL
      ) {
        throw new Error('Unauthorized action request.');
      }

      for (const [id, plan] of pending) {
        if (plan.expiresAt <= Date.now()) {
          pending.delete(id);
        }
      }

      if (operation === 'history') {
        return request('/actions/history', 'GET');
      }

      if (operation === 'propose') {
        const command = payload?.command;

        if (
          typeof command !== 'string' ||
          !command.trim() ||
          command.length > 300
        ) {
          throw new Error('Invalid action command.');
        }

        const result = await request(
          '/actions/propose',
          'POST',
          { command }
        );

        if (
          result.status === 'awaiting_confirmation' &&
          Array.isArray(result.actions)
        ) {
          pending.set(result.action_id, {
            actions: result.actions,
            owner: event.sender.id,
            expiresAt: Date.now() +
              result.expires_in * 1000,
          });
        }

        return result;
      }

      if (operation === 'confirm') {
        const id = payload?.action_id;
        const approved = payload?.approved;

        if (
          typeof id !== 'string' ||
          typeof approved !== 'boolean'
        ) {
          throw new Error('Invalid confirmation.');
        }

        const plan = pending.get(id);

        if (
          !plan ||
          plan.owner !== event.sender.id ||
          confirming.has(id)
        ) {
          throw new Error(
            'Action expired or unavailable.'
          );
        }

        confirming.add(id);

        try {
          let nativeApproved = false;

          if (approved) {
            const parent = BrowserWindow.fromWebContents(
              event.sender
            );

            if (!parent || parent.isDestroyed()) {
              throw new Error('Window unavailable.');
            }

            const result = await dialog.showMessageBox(
              parent,
              {
                type: 'warning',
                title: 'NOVA — Action Permission',
                message: 'Allow NOVA to execute this plan?',
                detail: JSON.stringify(
                  plan.actions,
                  null,
                  2
                ),
                buttons: ['Cancel', 'Allow'],
                defaultId: 0,
                cancelId: 0,
                noLink: true,
              }
            );

            nativeApproved = result.response === 1;
          }

          pending.delete(id);

          return await request(
            '/actions/confirm',
            'POST',
            {
              action_id: id,
              approved:
                nativeApproved &&
                plan.expiresAt > Date.now(),
            }
          );
        } finally {
          confirming.delete(id);
        }
      }

      throw new Error('Unsupported action operation.');
    }
  );
}

module.exports = { registerActionGateway };
