export default function AudioPlayer({ audioUrl, onReplay, onStop }) {
  return (
    <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem' }}>
      <audio src={audioUrl} controls />
      <button onClick={onReplay}>Replay</button>
      <button onClick={onStop}>Stop</button>
    </div>
  );
}
