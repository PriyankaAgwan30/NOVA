export default function VoiceSettings({ settings, onChange }) {
  return (
    <div style={{ display: 'grid', gap: '0.5rem', marginTop: '1rem' }}>
      <label>
        Whisper Model
        <select value={settings.whisperModel} onChange={(event) => onChange('whisperModel', event.target.value)} style={{ display: 'block', width: '100%', marginTop: '0.25rem' }}>
          <option value="tiny">tiny</option>
          <option value="base">base</option>
          <option value="small">small</option>
        </select>
      </label>
      <label>
        Piper Voice
        <input value={settings.piperVoice} onChange={(event) => onChange('piperVoice', event.target.value)} style={{ display: 'block', width: '100%', marginTop: '0.25rem' }} />
      </label>
      <label>
        Speech Rate
        <input type="range" min="0.5" max="2" step="0.1" value={settings.speechRate} onChange={(event) => onChange('speechRate', event.target.value)} style={{ display: 'block', width: '100%', marginTop: '0.25rem' }} />
      </label>
      <label>
        Speech Volume
        <input type="range" min="0.5" max="2" step="0.1" value={settings.speechVolume} onChange={(event) => onChange('speechVolume', event.target.value)} style={{ display: 'block', width: '100%', marginTop: '0.25rem' }} />
      </label>
    </div>
  );
}
