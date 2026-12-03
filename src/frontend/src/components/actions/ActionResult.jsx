export default function ActionResult({ result }) {
  if (!result) return null;

  return (
    <section
      role="status"
      className={
        'actions-result ' +
        (result.success ? 'success' : 'blocked')
      }
    >
      <strong>{result.status.toUpperCase()}</strong>

      <p>{result.message}</p>

      {result.results?.map((item, index) => (
        <div
          className="actions-result-step"
          key={index}
        >
          <strong>
            {item.step}.{' '}
            {item.action.replaceAll('_', ' ')}
          </strong>

          <pre>
            {JSON.stringify(item.data, null, 2)}
          </pre>
        </div>
      ))}
    </section>
  );
}
