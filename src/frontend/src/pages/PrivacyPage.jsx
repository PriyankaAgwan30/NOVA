import { useEffect, useRef, useState } from 'react';

import api from '../services/api';
import { memoryApi } from '../services/memoryApi';
import { conversationApi } from '../services/conversationApi';

import '../components/privacy/privacy.css';

function StatusCard({ label, value, good, detail }) {
  return (
    <article className="privacy-card">
      <small>{label}</small>

      <strong className={
        good ? 'privacy-good' : 'privacy-warning'
      }>
        {value}
      </strong>

      <p>{detail}</p>
    </article>
  );
}

export default function PrivacyPage({ onNavigate }) {
  const [data, setData] = useState(null);
  const [history, setHistory] = useState(null);
  const [memory, setMemory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const requestId = useRef(0);

  async function refresh() {
    const id = ++requestId.current;

    setLoading(true);
    setError('');
    setData(null);
    setHistory(null);
    setMemory(null);

    const results = await Promise.allSettled([
      api.get('/privacy/status', { timeout: 20000 }),
      conversationApi.settings(),
      memoryApi.settings(),
    ]);

    if (id !== requestId.current) return;

    if (results[0].status === 'fulfilled') {
      setData(results[0].value.data.data);
    } else {
      setError('Unable to inspect local security.');
    }

    if (results[1].status === 'fulfilled') {
      setHistory(results[1].value.enabled);
    }

    if (results[2].status === 'fulfilled') {
      setMemory(results[2].value.enabled);
    }

    setLoading(false);
  }

  useEffect(() => {
    refresh();

    return () => {
      requestId.current += 1;
    };
  }, []);

  const settingLabel = value =>
    value === true
      ? 'Enabled'
      : value === false
        ? 'Disabled'
        : 'Unknown';

  return (
    <main className="nova-privacy">
      <header className="privacy-heading">
        <div>
          <h1>Privacy & Security</h1>
          <p>Your local data protection controls.</p>
        </div>

        <button disabled={loading} onClick={refresh}>
          {loading ? 'Checking...' : 'Refresh'}
        </button>
      </header>

      {error && (
        <p role="alert" className="privacy-warning">
          {error}
        </p>
      )}

      {loading && (
        <p role="status">Inspecting security...</p>
      )}

      {data && (
        <>
          <h2>Security overview</h2>

          <div className="privacy-grid">
            <StatusCard
              label="Encrypted vault"
              value={data.vault_status}
              good={data.vault_status === 'Mounted'}
              detail="Current mount status. Encryption was configured during vault creation."
            />

            <StatusCard
              label="Backend authentication"
              value={data.backend_authentication}
              good={data.backend_authentication === 'Configured'}
              detail="Desktop session authentication configuration."
            />

            <StatusCard
              label="Encryption credentials"
              value={data.credential_status}
              good={data.credential_status === 'Protected key file'}
              detail="Keychain-backed safeStorage key file permissions."
            />

            <StatusCard
              label="System disk encryption"
              value={data.filevault}
              good={data.filevault === 'Enabled'}
              detail="Current macOS FileVault status."
            />

            <StatusCard
              label="POSIX file permissions"
              value={data.permissions.status}
              good={data.permissions.status === 'Owner only'}
              detail={
                `${data.permissions.checked} entries inspected; ` +
                `${data.permissions.insecure} insecure entries.`
              }
            />

            <StatusCard
              label="Data migration"
              value={data.migration}
              good={data.migration === 'Completion marker present'}
              detail="Migration completion marker inspection."
            />
          </div>

          <h2>Offline configuration</h2>

          <section className="privacy-panel">
            {[
              ['Hugging Face offline mode', data.offline.huggingface],
              ['Transformers offline mode', data.offline.transformers],
              ['Chroma telemetry disabled', data.offline.telemetry_disabled],
            ].map(([label, enabled]) => (
              <div className="privacy-row" key={label}>
                <span>{label}</span>

                <strong className={
                  enabled ? 'privacy-good' : 'privacy-warning'
                }>
                  {enabled ? 'Configured' : 'Not configured'}
                </strong>
              </div>
            ))}

            <div className="privacy-row">
              <span>Network protection</span>
              <strong className="privacy-warning">
                {data.offline.network_enforcement}
              </strong>
            </div>

            <p>
              NOVA uses a dedicated loopback AI runtime
              with cloud functionality disabled. Operating
              system-level outbound network isolation has
              not been verified.
            </p>
          </section>

          <h2>Migration safety</h2>

          <section className="privacy-panel">
            <strong className="privacy-warning">
              Original migration copies: {data.legacy_data}
            </strong>

            <p>
              Original private data may remain outside
              the application vault. Public model files
              are excluded from this check.
            </p>
          </section>
        </>
      )}

      <h2>Local data management</h2>

      <section className="privacy-panel">
        {[
          ['Conversation history', settingLabel(history), 'chat'],
          ['Personalized memory', settingLabel(memory), 'memory'],
          ['Local documents', 'PDFs and retrieval indexes', 'documents'],
          ['Computer actions', 'Local action history', 'actions'],
        ].map(([label, detail, page]) => (
          <div className="privacy-row" key={page}>
            <div>
              <strong>{label}</strong>
              <p>{detail}</p>
            </div>

            <button onClick={() => onNavigate(page)}>
              Manage
            </button>
          </div>
        ))}
      </section>

      <section className="privacy-panel">
        <h3>Privacy information</h3>

        <p>
          Quit NOVA to close encrypted storage.
          The vault is accessible while mounted.
        </p>

        <p>
          Disabling memory or history does not erase
          previously saved information.
        </p>

        <p>
          Deleting records does not guarantee forensic
          erasure from backups or storage devices.
        </p>
      </section>

      {data && (
        <footer className="privacy-footer">
          Last checked: {
            new Date(data.checked_at).toLocaleString()
          }
        </footer>
      )}
    </main>
  );
}
