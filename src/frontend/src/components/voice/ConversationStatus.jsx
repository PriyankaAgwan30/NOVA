export default function ConversationStatus({ status }) {
  return <div style={{ marginTop: '0.5rem', color: status === 'error' ? '#f87171' : '#4ade80' }}>{status}</div>;
}
