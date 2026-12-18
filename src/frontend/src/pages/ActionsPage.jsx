
import ActionApproval from '../components/actions/ActionApproval';
import ActionResult from '../components/actions/ActionResult';

import { useEffect, useRef, useState } from 'react';

import {
  proposeAction,
  confirmAction,
  getActionHistory,
} from '../services/actionApi';

import '../components/actions/actions.css';

export default function ActionsPage({
  onBusyChange,
}) {
  const [command, setCommand] = useState('');
  const [pending, setPending] = useState(null);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const lock = useRef(false);

  useEffect(() => {
    onBusyChange?.(busy || !!pending);
  }, [busy, pending, onBusyChange]);

  useEffect(() => {
    return () => onBusyChange?.(false);
  }, [onBusyChange]);

  const refreshHistory = async () => {
    setHistory(await getActionHistory());
  };

  useEffect(() => {
    refreshHistory().catch(() => {
      setError('Unable to load action history.');
    });
  }, []);

  const requestAction = async (text) => {
    if (!text.trim() || lock.current || pending) return;

    lock.current = true;
    setBusy(true);
    setError('');
    setResult(null);

    try {
      const response = await proposeAction(text);

      if (response.status === 'awaiting_confirmation') {
        setPending(response);
      } else {
        setResult(response);
      }

      setCommand('');
      await refreshHistory();
    } catch {
      setError('Unable to prepare action.');
    } finally {
      lock.current = false;
      setBusy(false);
    }
  };

  const respondToAction = async (approved) => {
    if (!pending || lock.current) return;

    lock.current = true;
    setBusy(true);
    setError('');

    try {
      const response = await confirmAction(
        pending.action_id,
        approved
      );

      setPending(null);
      setResult(response);

      await refreshHistory();
    } catch {
      setPending(null);
      setError(
        'Action result unavailable. Check the application and history.'
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  };

  return (
    <div className="nova-actions">
      <header className="actions-header">
        <h1>Computer assistance</h1>
        <p>
          Let NOVA help with tasks on your computer.
        </p>
      </header>

      <section className="actions-panel">
        <h3>Suggested tasks</h3>

        <div className="actions-app-grid">
          {[
            ['Calculator', '＋', 'Open Calculator'],
            ['Battery', '▰', 'Show battery'],
            ['Storage', '▤', 'Show storage'],
            ['System', '⚙', 'Show system'],
            ['Workspace', '▣', 'Open workspace'],
            ['Notes', '▤'],
            ['TextEdit', '▧'],
          ].map(([app, symbol, request]) => (
            <button
              key={app}
              className="actions-app"
              disabled={busy || !!pending}
              onClick={() =>
                requestAction(request || `Open ${app}`)
              }
            >
              <span>{symbol}</span>
              <strong>{app}</strong>
              <small>Request action</small>
            </button>
          ))}
        </div>

        <form
          className="actions-form"
          onSubmit={(event) => {
            event.preventDefault();
            requestAction(command);
          }}
        >
          <input
            value={command}
            maxLength={300}
            disabled={busy || !!pending}
            placeholder="Try: Create a folder named Reports in workspace"
            onChange={(event) =>
              setCommand(event.target.value)
            }
          />

          <button
            className="actions-primary"
            disabled={
              busy || !!pending || !command.trim()
            }
          >
            Request action
          </button>
        </form>
      </section>


      <ActionApproval
        pending={pending}
        busy={busy}
        onRespond={respondToAction}
      />

      <ActionResult result={result} />

      {error && (
        <div className="actions-result blocked" role="alert">
          {error}
        </div>
      )}

      <section className="actions-panel">
        <h3>Activity history</h3>

        <div className="actions-history">
          {history.length === 0 && (
            <p>No actions recorded yet.</p>
          )}

          {history.map((item, index) => (
            <div
              className="actions-history-row"
              key={`${item.action_id}-${index}`}
            >
              <strong>
                {item.action || item.application || 'Unsupported action'}
              </strong>

              <span className={`action-state ${item.status}`}>
                {item.status}
              </span>

              <small>
                {new Date(item.timestamp).toLocaleTimeString()}
              </small>
            </div>
          ))}
        </div>
      </section>

      <footer className="actions-footer">
        Workspace-only file changes · Mandatory confirmation
        · No arbitrary shell commands
      </footer>
    </div>
  );
}
