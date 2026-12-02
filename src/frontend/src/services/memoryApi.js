import api from './api';

export const memoryApi = {
  async list() {
    return (await api.get('/memory')).data.data.memories;
  },

  async settings() {
    return (await api.get('/memory/settings')).data.data;
  },

  async setEnabled(enabled) {
    return (
      await api.put('/memory/settings', { enabled })
    ).data.data;
  },

  async create(payload) {
    return (await api.post('/memory', payload)).data.data;
  },

  async update(memory, updates) {
    return (
      await api.put(`/memory/${memory.id}`, {
        memory_type: memory.memory_type,
        ...updates,
      })
    ).data.data;
  },

  async remove(memory) {
    return (
      await api.delete(`/memory/${memory.id}`, {
        params: {
          memory_type: memory.memory_type,
        },
      })
    ).data.data;
  },

  async search(query) {
    return (
      await api.post('/memory/search', {
        query,
        limit: 20,
      })
    ).data.data.memories;
  },

  async propose(message) {
    return (
      await api.post('/memory/propose', { message })
    ).data.data.proposals;
  },

  async clear() {
    return (
      await api.post('/memory/clear', {
        confirm: true,
      })
    ).data.data;
  },
};
