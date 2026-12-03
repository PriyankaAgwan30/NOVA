import api from './api';

async function actionRequest(method, path, data) {
  if (!window.novaActions?.getToken) {
    throw new Error(
      'Computer control requires the NOVA desktop application.'
    );
  }

  const token = await window.novaActions.getToken();

  const response = await api.request({
    method,
    url: path,
    data,
    headers: {
      'X-Nova-Action-Token': token,
    },
  });

  return response.data;
}

export function proposeAction(command) {
  return actionRequest('post', '/actions/propose', {
    command,
  });
}

export function confirmAction(actionId, approved) {
  return actionRequest('post', '/actions/confirm', {
    action_id: actionId,
    approved,
  });
}

export async function getActionHistory() {
  const result = await actionRequest(
    'get',
    '/actions/history'
  );

  return result.data;
}
