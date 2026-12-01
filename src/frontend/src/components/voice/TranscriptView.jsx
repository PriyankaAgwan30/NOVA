export default function TranscriptView({ transcript, response }) {
  if (!transcript && !response) return null;
  return (
    <div style={{ marginTop: '0.75rem', padding: '0.75rem', borderRadius: '12px', background: '#111827', color: '#f9fafb' }}>
      {transcript ? <div><strong>Transcript:</strong> {transcript}</div> : null}
      {response ? <div style={{ marginTop: '0.35rem' }}><strong>Response:</strong> {response}</div> : null}
    </div>
  );
}
