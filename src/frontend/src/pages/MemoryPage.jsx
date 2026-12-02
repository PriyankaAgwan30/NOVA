import { useEffect, useState } from 'react';
import { memoryApi } from '../services/memoryApi';
import '../components/memory/memory.css';

export default function MemoryPage() {
  const [memories, setMemories] = useState([]);
  const [enabled, setEnabled] = useState(false);
  const [query, setQuery] = useState('');
  const [text, setText] = useState('');
  const [editing, setEditing] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');

  async function refresh() {
    const [items, settings] = await Promise.all([
      memoryApi.list(),
      memoryApi.settings(),
    ]);

    setMemories(items);
    setEnabled(settings.enabled);
  }

  useEffect(() => {
    refresh()
      .catch(() => setError('Unable to load local memories.'))
      .finally(() => setBusy(false));
  }, []);

  async function run(operation) {
    if (busy) return;

    setBusy(true);
    setError('');

    try {
      await operation();
    } catch {
      setError(
        'Memory operation failed. Refresh to check the current state.'
      );
    } finally {
      setBusy(false);
    }
  }

  function save() {
    if (!text.trim()) return;

    run(async () => {
      if (editing) {
        await memoryApi.update(editing, {
          text: text.trim(),
        });
      } else {
        await memoryApi.create({
          text: text.trim(),
          profile: true,
          source: 'manual',
        });
      }

      setText('');
      setEditing(null);
      await refresh();
    });
  }

  return (
    <section className="memory-page">
      <h1>Memory</h1>

      <p className="memory-muted">
        Manage information Nova remembers about you.
        Your memories are stored on this device.
      </p>

      <div className="memory-panel">
        <label className="memory-toggle">
          <div>
            <strong>Personalized memory</strong>
            <p className="memory-muted">
              Allow Nova to retrieve saved memories and
              suggest new ones during conversations.
            </p>
          </div>

          <input
            type="checkbox"
            checked={enabled}
            disabled={busy}
            onChange={event => {
              const value = event.target.checked;

              run(async () => {
                await memoryApi.setEnabled(value);
                setEnabled(value);
              });
            }}
          />
        </label>
      </div>

      <div className="memory-panel">
        <h3>{editing ? 'Edit memory' : 'Add memory'}</h3>

        <textarea
          value={text}
          maxLength={800}
          disabled={busy}
          placeholder="Something you want Nova to remember..."
          onChange={event => setText(event.target.value)}
        />

        <div className="memory-row">
          <button
            className="memory-primary"
            disabled={busy || !text.trim()}
            onClick={save}
          >
            {editing ? 'Save changes' : 'Save memory'}
          </button>

          {editing && (
            <button onClick={() => {
              setEditing(null);
              setText('');
            }}>
              Cancel
            </button>
          )}
        </div>
      </div>

      <div className="memory-row">
        <input
          value={query}
          maxLength={1000}
          placeholder="Search memories by meaning..."
          onChange={event => setQuery(event.target.value)}
        />

        <button
          disabled={busy || !query.trim()}
          onClick={() => run(async () => {
            setMemories(
              await memoryApi.search(query.trim())
            );
          })}
        >
          Search
        </button>

        <button
          disabled={busy}
          onClick={() => run(refresh)}
        >
          Refresh
        </button>
      </div>

      {error && <p role="alert">{error}</p>}

      <h3>Memories ({memories.length})</h3>

      {!busy && memories.length === 0 && (
        <p className="memory-muted">
          No matching memories.
        </p>
      )}

      {memories.map(memory => (
        <article
          className="memory-panel"
          key={`${memory.memory_type}:${memory.id}`}
        >
          <p>{memory.text}</p>

          <small className="memory-muted">
            {memory.category} · {memory.memory_type}
            {memory.archived ? ' · Archived' : ''}
            {memory.sensitive ? ' · Sensitive' : ''}
          </small>

          <div className="memory-row">
            <button
              disabled={busy}
              onClick={() => {
                setEditing(memory);
                setText(memory.text);
              }}
            >
              Edit
            </button>

            <button
              disabled={busy}
              onClick={() => run(async () => {
                await memoryApi.update(memory, {
                  archived: !memory.archived,
                });
                await refresh();
              })}
            >
              {memory.archived ? 'Restore' : 'Archive'}
            </button>

            <button
              className="memory-danger"
              disabled={busy}
              onClick={() => {
                if (!window.confirm('Delete this memory?')) {
                  return;
                }

                run(async () => {
                  await memoryApi.remove(memory);
                  await refresh();
                });
              }}
            >
              Delete
            </button>
          </div>
        </article>
      ))}

      <button
        className="memory-danger"
        disabled={busy}
        onClick={() => {
          if (!window.confirm(
            'Delete all saved memories? This cannot be undone in Nova.'
          )) return;

          run(async () => {
            await memoryApi.clear();
            setEditing(null);
            setText('');
            await refresh();
          });
        }}
      >
        Clear all memories
      </button>
    </section>
  );
}
