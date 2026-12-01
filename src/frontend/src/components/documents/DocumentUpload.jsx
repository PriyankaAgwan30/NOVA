
import { useRef, useState } from 'react';

const MAX_FILE_SIZE = 20 * 1024 * 1024;

export default function DocumentUpload({
  onUpload,
  disabled,
  uploading,
}) {
  const inputRef = useRef(null);

  const [error, setError] = useState('');

  const handleFile = async (event) => {
    const file = event.target.files?.[0];

    event.target.value = '';

    if (!file) return;

    setError('');

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF document.');
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setError('PDF must not exceed 20 MB.');
      return;
    }

    await onUpload(file);
  };

  return (
    <section className="nova-upload">
      <div className="nova-upload-icon">↑</div>

      <h3>Upload a document</h3>

      <p>
        Process and index your PDF locally.
      </p>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        onChange={handleFile}
        disabled={disabled}
        hidden
      />

      <button
        className="nova-primary"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
      >
        {uploading
          ? 'Processing and indexing...'
          : '+ Choose PDF'}
      </button>

      <small>Text-based PDF · Maximum 20 MB</small>

      {error && (
        <div className="nova-error" role="alert">
          {error}
        </div>
      )}
    </section>
  );
}
