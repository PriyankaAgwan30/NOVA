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

  async saveConversation(id, messages, model) {
    return (
      await api.post('/conversations/save', {
        conversation_id: id,
        messages: messages.map(message => ({
          role: message.role,
          content: message.content,
          model: message.model || null,
        })),
        model,
        confirm: true,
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

  async clear() {
    return (
      await api.post('/conversations/clear', {
        confirm: true,
      })
    ).data.data;
  },
};
