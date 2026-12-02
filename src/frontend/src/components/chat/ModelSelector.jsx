const MODEL_LABELS = {
  'phi3:mini': 'Fast — Phi-3 Mini (3.8B)',
  'gemma4:latest': 'Balanced — Gemma 4 (8B)',
};

export default function ModelSelector({
  value,
  onChange,
  options = [],
  disabled = false,
}) {
  return (
    <select
      value={value}
      onChange={onChange}
      disabled={disabled}
      aria-label="Select local AI model"
      style={{
        background: '#111827',
        color: '#f9fafb',
        border: '1px solid #374151',
        borderRadius: '8px',
        padding: '0.45rem 0.7rem',
        cursor: disabled ? 'not-allowed' : 'pointer',
      }}
    >
      {options.length === 0 && (
        <option value="">No models available</option>
      )}

      {options.map((option) => (
        <option key={option} value={option}>
          {MODEL_LABELS[option] || option}
        </option>
      ))}
    </select>
  );
}
