
import api from './api';

export async function listDocuments() {
  const response = await api.get('/documents');
  return response.data.data;
}

export async function getDocument(documentId) {
  const response = await api.get(`/documents/${documentId}`);
  return response.data.data;
}

export async function uploadDocument(file) {
  const formData = new FormData();

  formData.append('file', file);

  const response = await api.post(
    '/documents/upload',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  );

  return response.data.data;
}

export async function deleteDocument(documentId) {
  const response = await api.delete(
    `/documents/${documentId}`
  );

  return response.data;
}

export async function askDocument(documentId, question) {
  const response = await api.post('/rag/ask', {
    document_id: documentId,
    question,
  });

  return response.data;
}

export function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === 'string') {
    return detail;
  }

  if (error.code === 'ECONNABORTED') {
    return 'The operation timed out. Refresh before retrying.';
  }

  if (!error.response) {
    return 'Unable to connect to the local Nova backend.';
  }

  return 'Operation failed. Please try again.';
}
