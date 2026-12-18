import { useEffect, useRef } from 'react';

import './save-conversation.css';

export default function SaveConversationDialog({
  open,
  busy,
  error,
  onSave,
  onDiscard,
  onCancel,
}) {
  const dialogRef = useRef(null);
  const cancelRef = useRef(null);

  useEffect(() => {
    const dialog = dialogRef.current;

    if (!dialog) return;

    if (open && !dialog.open) {
      dialog.showModal();
      cancelRef.current?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      className="nova-save-dialog"
      aria-labelledby="nova-save-title"
      aria-describedby="nova-save-description"
      onCancel={event => {
        event.preventDefault();
        if (!busy) onCancel();
      }}
    >
      <h2 id="nova-save-title">
        Save this conversation?
      </h2>

      <p id="nova-save-description">
        Would you like to save your conversation
        before leaving?
      </p>

      <div className="nova-save-privacy">
        Saved conversations remain in NOVA's
        protected local storage.
      </div>

      {error && (
        <p className="nova-save-error" role="alert">
          {error}
        </p>
      )}

      <div className="nova-save-actions">
        <button
          type="button"
          className="nova-save-primary"
          disabled={busy}
          onClick={onSave}
        >
          {busy ? 'Saving...' : 'Save and close'}
        </button>

        <button
          type="button"
          disabled={busy}
          onClick={onDiscard}
        >
          Close without saving
        </button>

        <button
          ref={cancelRef}
          type="button"
          disabled={busy}
          onClick={onCancel}
        >
          Cancel
        </button>
      </div>
    </dialog>
  );
}
