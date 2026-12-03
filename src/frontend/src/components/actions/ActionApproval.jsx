import '../actions/actions.css';

export default function ActionApproval({
  pending,
  busy,
  onRespond,
}) {
  if (!pending) return null;

  return (
    <section className="actions-confirmation">
      <h3>Permission required</h3>

      <p>{pending.message}</p>

      <p>
        Risk: {pending.risk}
      </p>

      <div className="actions-plan">
        {pending.actions?.map((action, index) => (
          <div
            className="actions-plan-step"
            key={index}
          >
            <strong>
              {index + 1}.{' '}
              {action.action.replaceAll('_', ' ')}
            </strong>

            {Object.entries(action)
              .filter(([key]) => key !== 'action')
              .map(([key, value]) => (
                <div key={key}>
                  {key.replaceAll('_', ' ')}:{' '}
                  <span>{String(value)}</span>
                </div>
              ))}
          </div>
        ))}
      </div>

      <small>
        Approval expires after {pending.expires_in} seconds.
        Completed steps are not automatically undone.
      </small>

      <div className="actions-buttons">
        <button
          className="actions-approve"
          disabled={busy}
          onClick={() => onRespond(true)}
        >
          Approve and execute
        </button>

        <button
          className="actions-cancel"
          disabled={busy}
          onClick={() => onRespond(false)}
        >
          Cancel
        </button>
      </div>
    </section>
  );
}
