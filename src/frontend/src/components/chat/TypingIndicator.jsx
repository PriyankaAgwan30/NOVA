export default function TypingIndicator() {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', padding: '0.75rem 1rem', color: '#9ca3af' }}>
      <span>Nova is thinking</span>
      <span style={{ animation: 'pulse 1s infinite' }}>.</span>
      <span style={{ animation: 'pulse 1s infinite 0.2s' }}>.</span>
      <span style={{ animation: 'pulse 1s infinite 0.4s' }}>.</span>
    </div>
  );
}
