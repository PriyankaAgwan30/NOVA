async function actionRequest(operation, payload) {
  if (!window.novaActions?.request) {
    throw new Error(
      'Computer control requires the NOVA desktop application.'
    );
  }

  return window.novaActions.request(
    operation,
    payload
  );
}

export function proposeAction(command) {
  return actionRequest('propose', {
    command,
  });
}

export function confirmAction(actionId, approved) {
  return actionRequest('confirm', {
    action_id: actionId,
    approved,
  });
}

export async function getActionHistory() {
  const result = await actionRequest('history');
  return result.data;
}
