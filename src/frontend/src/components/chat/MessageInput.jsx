export default function MessageInput({ value, onChange, onSend, disabled, onKeyDown }) {
  return (
    <div style={{ display: 'flex', gap: '0.5rem', padding: '1rem', borderTop: '1px solid #374151' }}>
      <textarea
        value={value}
        onChange={onChange}
        onKeyDown={onKeyDown}
        disabled={disabled}
        rows={1}
        placeholder="Message Nova"
        style={{
          flex: 1,
          resize: 'none',
          borderRadius: '12px',
          border: '1px solid #374151',
          background: '#111827',
          color: '#f9fafb',
          padding: '0.8rem 1rem',
        }}
      />
      <button onClick={onSend} disabled={disabled} style={{ borderRadius: '12px', padding: '0 1rem', background: '#2563eb', color: 'white', border: 'none' }}>
        Send
      </button>
    </div>
  );
}
