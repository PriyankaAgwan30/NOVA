import api from './api';

export async function transcribeAudio(blob) {
  const form = new FormData();

  form.append('audio', blob, 'recording.webm');

  const response = await api.post(
    '/speech/transcribe',
    form,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      timeout: 180000,
    }
  );

  return response.data.text;
}

export async function synthesizeSpeech(text) {
  const response = await api.post(
    '/speech/synthesize',
    { text },
    {
      responseType: 'blob',
      timeout: 150000,
    }
  );

  return response.data;
}
