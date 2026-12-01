import { useEffect, useState } from 'react';
import axios from 'axios';

export default function MemoryPage() {
  const [memories, setMemories] = useState([]);
  const [query, setQuery] = useState('');
  const [message, setMessage] = useState('');

  useEffect(() => {
    axios.get('http://localhost:8000/memory').then((response) => setMemories(response.data.data.memories || [])).catch(() => setMessage('Unable to load memories'));
  }, []);

  const handleSearch = async () => {
    try {
      const response = await axios.post('http://localhost:8000/memory/search', { query, limit: 5 });
      setMemories(response.data.data.memories || []);
    } catch (error) {
      setMessage('Search failed');
    }
  };

  return (
    <div style={{ padding: '1rem', color: '#f9fafb', background: '#030712', minHeight: '100vh' }}>
      <h2>Memory Dashboard</h2>
      <p style={{ color: '#9ca3af' }}>Local long-term memory for Nova.</p>
      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search memories" style={{ flex: 1, padding: '0.6rem' }} />
        <button onClick={handleSearch}>Search</button>
      </div>
      {message ? <p>{message}</p> : null}
      <div style={{ display: 'grid', gap: '0.75rem' }}>
        {memories.map((memory) => (
          <div key={memory.id} style={{ border: '1px solid #374151', borderRadius: '12px', padding: '0.75rem', background: '#111827' }}>
            <div style={{ fontWeight: 600 }}>{memory.text}</div>
            <div style={{ color: '#9ca3af', fontSize: '0.9rem' }}>{memory.category} · {memory.memory_type} · importance {memory.importance}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
