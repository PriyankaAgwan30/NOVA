export default function ModelSelector({ value, onChange, options = [] }) {
  return (
    <select value={value} onChange={onChange} style={{ background: '#111827', color: '#f9fafb', border: '1px solid #374151', borderRadius: '8px', padding: '0.45rem 0.7rem' }}>
      {options.map((option) => (
        <option key={option} value={option}>
          {option}
        </option>
      ))}
    </select>
  );
}
