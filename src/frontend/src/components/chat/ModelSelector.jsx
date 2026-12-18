const MODEL_LABELS = {
  'phi3:mini': 'Phi-3 Mini · Fast',
  'gemma4:latest': 'Gemma 4 · Balanced',
};

export default function ModelSelector({
  value,
  onChange,
  options = [],
  disabled = false,
}) {
  return (
    <select
      className="nova-model-selector"
      value={value}
      onChange={onChange}
      disabled={disabled}
      aria-label="Select local AI model"
    >
      {options.length === 0 && (
        <option value="">No models available</option>
      )}

      {options.map(option => (
        <option key={option} value={option}>
          {MODEL_LABELS[option] || option}
        </option>
      ))}
    </select>
  );
}
