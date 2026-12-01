export default function RecordingIndicator({ duration }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#f87171', marginTop: '0.5rem' }}>
      <span style={{ width: '10px', height: '10px', borderRadius: '50%', background: '#f87171', display: 'inline-block', animation: 'pulse 1s infinite' }} />
      <span>Recording {duration}s</span>
    </div>
  );
}
