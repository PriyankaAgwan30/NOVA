import { useEffect, useState } from 'react';

import { conversationApi } from '../../services/conversationApi';
import './conversation.css';

export default function ConversationHistory({
  activeId,
  refreshKey,
  disabled,
  online,
  onOpen,
  onDeleted,
  onSettingsChanged,
}) {
  const [conversations, setConversations] = useState([]);
  const [query, setQuery] = useState('');
  const [enabled, setEnabled] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [title, setTitle] = useState('');

  useEffect(() => {
    if (!online) return;

    let active = true;

    conversationApi.settings()
      .then(settings => {
        if (active) {
          setEnabled(settings.enabled);
          onSettingsChanged(settings.enabled);
        }
      })
      .catch(() => {
        if (active) {
          setError('Unable to load history settings.');
        }
      });

    return () => {
      active = false;
    };
  }, [online, onSettingsChanged]);

  useEffect(() => {
    if (!online) return;

    let active = true;

    const timer = window.setTimeout(async () => {
      try {
        const items = await conversationApi.list(query);

        if (active) setConversations(items);
      } catch {
        if (active) {
          setError('Unable to load conversations.');
        }
      }
    }, 250);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [query, refreshKey, online]);

  async function refresh() {
    setConversations(
      await conversationApi.list(query)
    );
  }

  async function run(operation) {
    if (disabled || busy || !online) return;

    setBusy(true);
    setError('');

    try {
      await operation();
    } catch {
      setError('Conversation operation failed.');
    } finally {
      setBusy(false);
    }
  }

  function saveTitle(id) {
    if (!title.trim()) return;

    run(async () => {
      await conversationApi.rename(id, title.trim());
      setEditingId(null);
      setTitle('');
      await refresh();
    });
  }

  const locked = disabled || busy || !online;

  return (
    <section className="conversation-history">
      <div className="conversation-heading">
        Chat history
      </div>

      <label className="conversation-setting">
        <input
          type="checkbox"
          checked={enabled}
          disabled={locked}
          onChange={event => {
            const value = event.target.checked;

            run(async () => {
              await conversationApi.setEnabled(value);
              setEnabled(value);
              onSettingsChanged(value);
            });
          }}
        />
        Save new chats locally
      </label>

      {!enabled && (
        <small className="conversation-muted">
          New messages will not be saved.
        </small>
      )}

      <input
        className="conversation-search"
        value={query}
        maxLength={500}
        placeholder="Search chats..."
        aria-label="Search conversations"
        onChange={event => setQuery(event.target.value)}
      />

      {error && (
        <small role="alert" className="conversation-error">
          {error}
        </small>
      )}

      <div className="conversation-list">
        {conversations.length === 0 && (
          <small className="conversation-muted">
            No saved conversations.
          </small>
        )}

        {conversations.map(item => (
          <article
            key={item.id}
            className={
              'conversation-item' +
              (activeId === item.id ? ' selected' : '')
            }
          >
            {editingId === item.id ? (
              <>
                <input
                  value={title}
                  maxLength={120}
                  disabled={locked}
                  onChange={event => setTitle(event.target.value)}
                  onKeyDown={event => {
                    if (event.key === 'Enter') {
                      saveTitle(item.id);
                    }
                  }}
                />

                <div className="conversation-actions">
                  <button
                    disabled={locked}
                    onClick={() => saveTitle(item.id)}
                  >
                    Save
                  </button>

                  <button onClick={() => setEditingId(null)}>
                    Cancel
                  </button>
                </div>
              </>
            ) : (
              <>
                <button
                  className="conversation-open"
                  title={item.title}
                  disabled={locked}
                  onClick={() => run(() => onOpen(item.id))}
                >
                  {item.title}
                </button>

                <small className="conversation-muted">
                  {item.message_count} messages
                </small>

                <div className="conversation-actions">
                  <button
                    disabled={locked}
                    onClick={() => {
                      setEditingId(item.id);
                      setTitle(item.title);
                    }}
                  >
                    Rename
                  </button>

                  <button
                    disabled={locked}
                    className="conversation-delete"
                    onClick={() => {
                      if (!window.confirm(
                        'Delete this conversation?'
                      )) return;

                      run(async () => {
                        await conversationApi.remove(item.id);
                        onDeleted(item.id);
                        await refresh();
                      });
                    }}
                  >
                    Delete
                  </button>
                </div>
              </>
            )}
          </article>
        ))}
      </div>

      {conversations.length > 0 && (
        <button
          className="conversation-delete"
          disabled={locked}
          onClick={() => {
            if (!window.confirm(
              'Delete all saved conversations? Approved memories will remain.'
            )) return;

            run(async () => {
              await conversationApi.clear();
              onDeleted(null);
              await refresh();
            });
          }}
        >
          Clear all chats
        </button>
      )}
    </section>
  );
}
