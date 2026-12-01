
import { useEffect, useRef, useState } from 'react';

import {
  proposeAction,
  confirmAction,
  getActionHistory,
} from '../services/actionApi';

import '../components/actions/actions.css';

export default function ActionsPage() {
  const [command, setCommand] = useState('');
  const [pending, setPending] = useState(null);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const lock = useRef(false);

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
        <h1>Safe Computer Control</h1>
        <p>
          Control approved applications with your permission.
        </p>
      </header>

      <section className="actions-panel">
        <h3>Available applications</h3>

        <div className="actions-app-grid">
          {[
            ['Calculator', '＋'],
            ['Notes', '▤'],
            ['TextEdit', '▧'],
          ].map(([app, symbol]) => (
            <button
              key={app}
              className="actions-app"
              disabled={busy || !!pending}
              onClick={() =>
                requestAction(`Open ${app}`)
              }
            >
              <span>{symbol}</span>
              <strong>{app}</strong>
              <small>Request launch</small>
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
            placeholder="Try: Open Calculator"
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

      {pending && (
        <section className="actions-confirmation">
          <h3>Permission required</h3>

          <p>{pending.message}</p>

          <p>
            Action: Open application
            {' · '}
            Risk: Low
          </p>

          <small>
            Confirmation expires after 60 seconds.
          </small>

          <div className="actions-buttons">
            <button
              className="actions-approve"
              disabled={busy}
              onClick={() => respondToAction(true)}
            >
              Approve and execute
            </button>

            <button
              className="actions-cancel"
              disabled={busy}
              onClick={() => respondToAction(false)}
            >
              Cancel
            </button>
          </div>
        </section>
      )}

      {result && (
        <section
          role="status"
          className={
            'actions-result ' +
            (result.success ? 'success' : 'blocked')
          }
        >
          <strong>{result.status.toUpperCase()}</strong>
          <p>{result.message}</p>
        </section>
      )}

      {error && (
        <div className="actions-result blocked" role="alert">
          {error}
        </div>
      )}

      <section className="actions-panel">
        <h3>Local action history</h3>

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
                {item.application || 'Unsupported action'}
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
        Allowlisted applications only · Mandatory confirmation
        · No arbitrary shell commands
      </footer>
    </div>
  );
}
