import { useEffect, useState } from 'react';
import api from '../services/api';

import '../components/system/system.css';

export default function SystemPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSystem = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await api.get('/system/models', {
        timeout: 15000,
      });

      setData(response.data.data);
    } catch {
      setError('Unable to inspect the local AI runtime.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSystem();
  }, []);

  const hardware = data?.profile.hardware;
  const recommendation = data?.profile.recommendation;

  return (
    <main className="nova-system">
      <div className="system-heading">
        <div>
          <h1>System & Models</h1>
          <p>Local hardware and AI configuration</p>
        </div>

        <button
          onClick={loadSystem}
          disabled={loading}
        >
          {loading ? 'Checking...' : 'Refresh'}
        </button>
      </div>

      {error && (
        <div className="system-error" role="alert">
          {error}
        </div>
      )}

      {loading && !data && <p>Detecting hardware...</p>}

      {data && (
        <>
          <section className="system-edition">
            <small>Recommended hardware profile</small>
            <h2>NOVA {recommendation.edition}</h2>
            <p>
              Recommended model:{' '}
              {recommendation.recommended_model || 'None'}
            </p>
          </section>

          <h2>Computer configuration</h2>

          <div className="system-grid">
            {[
              ['Processor', hardware.processor],
              ['Memory', `${hardware.ram_gb ?? 'Unknown'} GiB`],
              ['Architecture', hardware.architecture],
              ['Operating system', hardware.operating_system],
              ['CPU cores', hardware.logical_cpu_cores],
              ['Available storage',
                `${hardware.available_storage_gb} GiB`],
            ].map(([label, value]) => (
              <div className="system-card" key={label}>
                <small>{label}</small>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <h2>Installed local models</h2>

          <p className="system-muted">
            Suggested default: {data.selected_model || 'None'}
          </p>

          {data.models.length === 0 && (
            <p>No installed models were detected.</p>
          )}

          {data.models.map(model => (
            <section
              className="system-model"
              key={model.name}
            >
              <div>
                <strong>{model.name}</strong>

                <p>
                  {model.size_gib} GiB ·{' '}
                  {model.parameters} ·{' '}
                  {model.quantization}
                </p>
              </div>

              <span className={
                model.suitable
                  ? 'system-compatible'
                  : 'system-warning'
              }>
                {model.recommended
                  ? 'Recommended'
                  : model.compatibility}
              </span>
            </section>
          ))}

          <section className="system-card">
            <h3>Local-first configuration</h3>
            <p>Automatic model downloads: Disabled</p>
            <p>Model recommendations: Preliminary</p>
            <p>Inference runtime: Local Ollama</p>
          </section>

          <p className="system-muted">
            Compatibility estimates are based on model
            size and total system memory. Actual
            performance may vary.
          </p>
        </>
      )}
    </main>
  );
}
