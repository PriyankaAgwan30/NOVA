import api from './api';

export const conversationApi = {
  async list(query = '') {
    const response = await api.get('/conversations', {
      params: { query },
    });

    return response.data.data.conversations;
  },

  async get(id) {
    return (
      await api.get(`/conversations/${id}`)
    ).data.data;
  },

  async saveTurn(id, userMessage, assistantMessage, model) {
    return (
      await api.post('/conversations/turn', {
        conversation_id: id,
        user_message: userMessage,
        assistant_message: assistantMessage,
        model,
      })
    ).data.data;
  },

  async rename(id, title) {
    return (
      await api.put(`/conversations/${id}`, { title })
    ).data.data;
  },

  async remove(id) {
    return (
      await api.delete(`/conversations/${id}`)
    ).data.data;
  },

  async settings() {
    return (
      await api.get('/conversations/settings')
    ).data.data;
  },

  async setEnabled(enabled) {
    return (
      await api.put('/conversations/settings', {
        enabled,
      })
    ).data.data;
  },

  async clear() {
    return (
      await api.post('/conversations/clear', {
        confirm: true,
      })
    ).data.data;
  },
};
