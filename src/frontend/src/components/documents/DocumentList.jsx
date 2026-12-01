
function formatSize(bytes) {
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function DocumentList({
  documents,
  selectedId,
  onSelect,
  onDelete,
  disabled,
}) {
  return (
    <section className="nova-library">
      <h3>Document library ({documents.length})</h3>

      {documents.length === 0 && (
        <p className="nova-muted">
          No documents uploaded yet.
        </p>
      )}

      {documents.map((document) => (
        <div
          key={document.document_id}
          className={
            'nova-document-item ' +
            (
              selectedId === document.document_id
                ? 'selected'
                : ''
            )
          }
        >
          <button
            className="nova-document-select"
            disabled={
              disabled || document.status !== 'indexed'
            }
            onClick={() => onSelect(document.document_id)}
          >
            <strong>{document.filename}</strong>

            <span>
              {document.total_pages} pages ·{' '}
              {formatSize(document.file_size)}
            </span>

            <span
              className={`nova-status ${document.status}`}
            >
              {document.status}
            </span>
          </button>

          <button
            className="nova-delete"
            disabled={disabled}
            onClick={() => onDelete(document)}
            title="Delete document"
            aria-label={`Delete ${document.filename}`}
          >
            ×
          </button>
        </div>
      ))}
    </section>
  );
}
