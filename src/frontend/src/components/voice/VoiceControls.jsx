import { useEffect, useRef, useState } from 'react';

import {
  transcribeAudio,
  synthesizeSpeech,
} from '../../services/voiceApi';

export default function VoiceControls({
  disabled,
  onTranscript,
  lastResponse,
  onBusyChange,
}) {
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState('');

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const timerRef = useRef(null);
  const audioRef = useRef(null);
  const urlRef = useRef(null);
  const mountedRef = useRef(true);
  const busyRef = useRef(false);

  function updateStatus(next) {
    if (!mountedRef.current) return;

    setStatus(next);
    busyRef.current = next !== 'idle';
    onBusyChange(next !== 'idle');
  }

  function releaseMicrophone() {
    clearTimeout(timerRef.current);

    streamRef.current?.getTracks().forEach(
      track => track.stop()
    );

    streamRef.current = null;
  }

  function releaseAudio() {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }

    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    }
  }

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;

      if (recorderRef.current) {
        recorderRef.current.onstop = null;
        recorderRef.current.onerror = null;

        if (recorderRef.current.state !== 'inactive') {
          recorderRef.current.stop();
        }
      }

      releaseMicrophone();
      releaseAudio();
    };
  }, []);

  function stopRecording() {
    const recorder = recorderRef.current;

    if (recorder?.state === 'recording') {
      recorder.stop();
    }

    releaseMicrophone();
  }

  async function startRecording() {
    if (disabled || busyRef.current) return;

    setError('');
    updateStatus('requesting');

    try {
      if (window.novaMicrophone) {
        const permission =
          await window.novaMicrophone.requestPermission();

        if (!mountedRef.current) return;

        if (!permission.allowed) {
          if (permission.reason === 'system-denied') {
            setError(
              'Enable microphone access in System Settings, then click Speak again.'
            );
          } else {
            setError(
              'Microphone access was not granted. Click Speak to request access again.'
            );
          }

          updateStatus('idle');
          return;
        }
      }

      const stream =
        await navigator.mediaDevices.getUserMedia({
          audio: true,
          video: false,
        });

      if (!mountedRef.current) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }

      streamRef.current = stream;

      const recorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus',
      });

      recorderRef.current = recorder;

      const chunks = [];

      recorder.ondataavailable = event => {
        if (event.data.size > 0) {
          chunks.push(event.data);
        }
      };

      recorder.onerror = () => {
        recorder.onstop = null;
        releaseMicrophone();
        setError('Audio recording failed.');
        updateStatus('idle');
      };

      recorder.onstop = async () => {
        releaseMicrophone();

        if (!mountedRef.current) return;

        updateStatus('transcribing');

        try {
          const blob = new Blob(chunks, {
            type: 'audio/webm',
          });

          const text = await transcribeAudio(blob);

          if (mountedRef.current) {
            onTranscript(text);
          }

        } catch (err) {
          if (mountedRef.current) {
            setError(
              err.response?.data?.detail ||
              'Unable to recognize speech.'
            );
          }
        } finally {
          updateStatus('idle');
        }
      };

      recorder.start(250);

      updateStatus('recording');

      timerRef.current = setTimeout(
        stopRecording,
        60000
      );

    } catch {
      releaseMicrophone();

      if (mountedRef.current) {
        setError(
          'Microphone unavailable. Check macOS permissions.'
        );
        updateStatus('idle');
      }
    }
  }

  async function speakResponse() {
    if (disabled || busyRef.current || !lastResponse) return;

    setError('');
    releaseAudio();
    updateStatus('synthesizing');

    try {
      const blob = await synthesizeSpeech(
        lastResponse.slice(0, 8000)
      );

      if (!mountedRef.current) return;

      const url = URL.createObjectURL(blob);
      urlRef.current = url;

      const audio = new Audio(url);
      audioRef.current = audio;

      audio.onended = () => {
        releaseAudio();
        updateStatus('idle');
      };

      audio.onerror = () => {
        releaseAudio();
        setError('Audio playback failed.');
        updateStatus('idle');
      };

      updateStatus('playing');

      await audio.play();

    } catch {
      releaseAudio();

      if (mountedRef.current) {
        setError('Unable to generate or play speech.');
        updateStatus('idle');
      }
    }
  }

  const buttonStyle = {
    padding: '0.6rem 1rem',
    border: '1px solid #374151',
    borderRadius: '8px',
    background: '#1f2937',
    color: '#f9fafb',
    cursor: 'pointer',
  };

  const labels = {
    idle: 'Voice ready',
    requesting: 'Requesting microphone...',
    recording: 'Listening...',
    transcribing: 'Recognizing speech locally...',
    synthesizing: 'Generating speech locally...',
    playing: 'Speaking...',
  };

  return (
    <div style={{ padding: '0.5rem 1rem' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '0.75rem',
        flexWrap: 'wrap',
      }}>
        <button
          style={{
            ...buttonStyle,
            background:
              status === 'recording'
                ? '#991b1b'
                : '#1f2937',
          }}
          disabled={
            status !== 'recording' &&
            (disabled || status !== 'idle')
          }
          onClick={
            status === 'recording'
              ? stopRecording
              : startRecording
          }
        >
          {status === 'recording'
            ? '■ Stop recording'
            : '🎤 Speak'}
        </button>

        <button
          style={buttonStyle}
          disabled={
            status !== 'playing' &&
            (disabled || status !== 'idle' || !lastResponse)
          }
          onClick={
            status === 'playing'
              ? () => {
                  releaseAudio();
                  updateStatus('idle');
                }
              : speakResponse
          }
        >
          {status === 'playing'
            ? '■ Stop speaking'
            : '🔊 Read response'}
        </button>

        <span
          role="status"
          style={{ color: '#9ca3af', fontSize: '0.85rem' }}
        >
          {labels[status]}
        </span>
      </div>

      {error && (
        <div role="alert" style={{
          color: '#fca5a5',
          marginTop: '0.5rem',
        }}>
          {error}
        </div>
      )}
    </div>
  );
}
