
export default function SourceCitation({ source }) {
  return (
    <details className="nova-citation">
      <summary>
        <span className="nova-source-id">
          {source.source_id}
        </span>

        <strong>Page {source.page_number}</strong>

        <span className="nova-muted">
          Similarity: {source.similarity.toFixed(3)}
        </span>
      </summary>

      <div className="nova-source-content">
        <div className="nova-muted">
          {source.filename}
        </div>

        <p>{source.text}</p>
      </div>
    </details>
  );
}
