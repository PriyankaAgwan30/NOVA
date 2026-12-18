import { useEffect, useState } from 'react';
import api from '../services/api';

import '../components/system/system.css';

const modelLabels = {
  'phi3:mini': 'Phi-3 Mini',
  'gemma4:latest': 'Gemma 4',
};

function modelLabel(name) {
  return modelLabels[name] || name || 'None';
}

function memoryLabel(value) {
  return Number.isFinite(value)
    ? `${value} GiB`
    : 'Unknown';
}

export default function SystemPage() {
  const [profile, setProfile] = useState(null);
  const [inventory, setInventory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hardwareError, setHardwareError] = useState('');
  const [runtimeError, setRuntimeError] = useState('');

  const loadSystem = async () => {
    setLoading(true);
    setHardwareError('');
    setRuntimeError('');
    setProfile(null);
    setInventory(null);

    const [hardwareResult, modelResult] =
      await Promise.allSettled([
        api.get('/system/hardware', {
          timeout: 15000,
        }),
        api.get('/system/models', {
          timeout: 15000,
        }),
      ]);

    if (hardwareResult.status === 'fulfilled') {
      setProfile(hardwareResult.value.data.data);
    } else {
      setHardwareError(
        'Unable to inspect device information.'
      );
    }

    if (modelResult.status === 'fulfilled') {
      setInventory(modelResult.value.data.data);
    } else {
      setRuntimeError(
        'The local AI runtime is unavailable.'
      );
    }

    setLoading(false);
  };

  useEffect(() => {
    loadSystem();
  }, []);

  const hardware = profile?.hardware;
  const recommendation = profile?.recommendation;
  const configuration = profile?.configuration;

  const memoryBudget =
    recommendation?.model_memory_budget_gib;

  const memoryPercentage =
    hardware?.ram_gb > 0 &&
    Number.isFinite(memoryBudget)
      ? Math.min(
          100,
          Math.max(
            0,
            memoryBudget / hardware.ram_gb * 100
          )
        )
      : 0;

  const contextLimit =
    configuration?.context_window &&
    recommendation?.context_window
      ? Math.min(
          configuration.context_window,
          recommendation.context_window
        )
      : null;

  return (
    <main className="nova-system">
      <div className="system-heading">
        <div>
          <h1>AI models</h1>
          <p>Manage AI models on your device.</p>
        </div>

        <button
          onClick={loadSystem}
          disabled={loading}
        >
          {loading ? 'Checking...' : 'Refresh'}
        </button>
      </div>

      {loading && <p role="status">
        Checking device and local models...
      </p>}

      {hardwareError && (
        <div className="system-error" role="alert">
          {hardwareError}
        </div>
      )}

      {configuration && (
        <section className="system-edition">
          <small>Configured edition</small>
          <h2>{configuration.display_name}</h2>

          <span className={
            configuration.meets_memory_requirement === true
              ? 'system-compatible'
              : 'system-warning'
          }>
            {configuration.meets_memory_requirement === true
              ? 'Meets minimum memory requirement'
              : configuration.meets_memory_requirement === false
                ? 'Below minimum memory requirement'
                : 'Memory compatibility unknown'}
          </span>

          <p>
            Minimum memory:{' '}
            {memoryLabel(configuration.minimum_ram_gib)}
          </p>

          <p>
            Recommended hardware edition:{' '}
            {recommendation?.edition || 'Unknown'}
          </p>
        </section>
      )}

      {hardware && (
        <>
          <h2>Device information</h2>

          <div className="system-grid">
            {[
              ['Processor', hardware.processor],
              [
                hardware.apple_silicon
                  ? 'Unified memory'
                  : 'System memory',
                memoryLabel(hardware.ram_gb),
              ],
              [
                'Architecture',
                hardware.architecture?.toUpperCase(),
              ],
              [
                'Operating system',
                hardware.operating_system === 'Darwin'
                  ? 'macOS'
                  : hardware.operating_system,
              ],
              ['CPU cores', hardware.logical_cpu_cores],
              [
                'Available storage',
                memoryLabel(hardware.available_storage_gb),
              ],
            ].map(([label, value]) => (
              <div className="system-card" key={label}>
                <small>{label}</small>
                <strong>{value ?? 'Unknown'}</strong>
              </div>
            ))}
          </div>
        </>
      )}

      {recommendation && (
        <>
          <h2>Adaptive inference</h2>

          <section className="system-card">
            <small>Estimated model memory budget</small>

            <strong className="system-budget-value">
              {memoryLabel(memoryBudget)}
              {' / '}
              {memoryLabel(hardware?.ram_gb)}
            </strong>

            <div
              className="system-memory-track"
              role="meter"
              aria-label="Estimated model memory budget"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={memoryPercentage}
            >
              <div
                className="system-memory-fill"
                style={{
                  width: `${memoryPercentage}%`,
                }}
              />
            </div>

            <small>
              Estimated budget, not live memory usage.
            </small>

            <div className="system-detail-row">
              <span>Context window ceiling</span>
              <strong>
                {contextLimit
                  ? `${contextLimit} tokens`
                  : 'Unavailable'}
              </strong>
            </div>

            <div className="system-detail-row">
              <span>Hardware model range</span>
              <strong>
                {recommendation.model_range || 'None'}
              </strong>
            </div>

            <div className="system-detail-row">
              <span>Hardware model recommendation</span>
              <strong>
                {modelLabel(recommendation.recommended_model)}
              </strong>
            </div>
          </section>
        </>
      )}

      <h2>Installed AI models</h2>

      {runtimeError && (
        <div className="system-error" role="alert">
          {runtimeError}
          <p>
            Device information remains available
            when the backend is running.
          </p>
        </div>
      )}

      {inventory && (
        <>
          <p className="system-muted">
            Suggested installed model:{' '}
            {modelLabel(inventory.selected_model)}
          </p>

          {inventory.models.length === 0 && (
            <p>No installed models were detected.</p>
          )}

          {inventory.models.map(model => (
            <section
              className="system-model"
              key={model.name}
            >
              <div>
                <strong>{modelLabel(model.name)}</strong>

                <p>{model.name}</p>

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
        </>
      )}

      {configuration && (
        <>
          <h2>Configured model roles</h2>

          <section className="system-card">
            {[
              ['Default chat model', configuration.default_model],
              ['Document intelligence', configuration.rag_model],
              ['Computer assistance', configuration.action_model],
            ].map(([label, model]) => (
              <div
                className="system-detail-row"
                key={label}
              >
                <span>{label}</span>
                <strong>{modelLabel(model)}</strong>
              </div>
            ))}
          </section>
        </>
      )}

      <section className="system-card">
        <h3>Local-first configuration</h3>

        <p>Automatic model downloads: Disabled</p>

        <p>
          Local AI runtime:{' '}
          {inventory
            ? 'Available'
            : loading
              ? 'Checking'
              : 'Unavailable'}
        </p>

        <p>Hardware recommendations: Preliminary</p>
      </section>

      <p className="system-muted">
        Compatibility estimates use installed model size
        and total system memory. Actual inference memory,
        speed and model-specific context limits may vary.
        Performance validation is still required.
      </p>
    </main>
  );
}
