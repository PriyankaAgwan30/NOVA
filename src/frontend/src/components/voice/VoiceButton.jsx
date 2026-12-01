export default function VoiceButton({ onStart, onStop, isRecording, disabled }) {
  return (
    <button
      onClick={isRecording ? onStop : onStart}
      disabled={disabled}
      style={{
        borderRadius: '999px',
        width: '48px',
        height: '48px',
        border: 'none',
        background: isRecording ? '#ef4444' : '#2563eb',
        color: 'white',
        fontSize: '1.1rem',
      }}
    >
      {isRecording ? '■' : '🎤'}
    </button>
  );
}
