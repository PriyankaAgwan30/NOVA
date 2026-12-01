import { useEffect, useMemo, useRef, useState } from 'react';
import axios from 'axios';
import MessageBubble from './MessageBubble';
import MessageInput from './MessageInput';
import TypingIndicator from './TypingIndicator';
import ModelSelector from './ModelSelector';
import LoadingSpinner from './LoadingSpinner';
import VoiceButton from '../voice/VoiceButton';
import RecordingIndicator from '../voice/RecordingIndicator';
import AudioPlayer from '../voice/AudioPlayer';
import TranscriptView from '../voice/TranscriptView';
import VoiceSettings from '../voice/VoiceSettings';
import ConversationStatus from '../voice/ConversationStatus';

export default function ChatWindow() {
  const [messages, setMessages] = useState([{ role: 'assistant', content: 'Hello! I am Nova. Ask me anything.' }]);
  const [input, setInput] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('qwen2.5:7b');
  const [backendStatus, setBackendStatus] = useState('online');
  const [isRecording, setIsRecording] = useState(false);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [voiceStatus, setVoiceStatus] = useState('Ready');
  const [voiceSettings, setVoiceSettings] = useState({ whisperModel: 'tiny', piperVoice: 'en_US-lessac-medium', speechRate: 1, speechVolume: 1 });
  const [voiceTranscript, setVoiceTranscript] = useState('');
  const [voiceResponse, setVoiceResponse] = useState('');
  const [audioUrl, setAudioUrl] = useState('');
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isGenerating]);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const response = await axios.get('http://localhost:8000/models');
        const modelList = response.data || [];
        setModels(modelList);
        if (modelList.length && !modelList.includes(selectedModel)) {
          setSelectedModel(modelList[0]);
        }
      } catch (error) {
        setBackendStatus('offline');
      }
    };
    fetchModels();
  }, [selectedModel]);

  useEffect(() => {
    if (!isRecording) return;
    const interval = window.setInterval(() => setRecordingDuration((value) => value + 1), 1000);
    return () => window.clearInterval(interval);
  }, [isRecording]);

  const sendMessage = async () => {
    if (!input.trim() || isGenerating) return;

    const userMessage = input.trim();
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
    setInput('');
    setIsGenerating(true);

    try {
      const response = await axios.post('http://localhost:8000/chat', { message: userMessage });
      setMessages((prev) => [...prev, { role: 'assistant', content: response.data.response || 'No response' }]);
    } catch (error) {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'I’m in offline mode for now. I can still reply simply while the local model is unavailable.' }]);
      setBackendStatus('offline');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleVoiceToggle = async () => {
    if (isRecording) {
      setIsRecording(false);
      setVoiceStatus('Voice captured');
      return;
    }

    setIsRecording(true);
    setRecordingDuration(0);
    setVoiceStatus('Recording...');
  };

  const handleVoiceSubmit = async () => {
    try {
      setVoiceStatus('Processing voice...');
      const response = await axios.post('http://localhost:8000/chat/voice', { message: 'voice' });
      setVoiceTranscript(response.data.transcript || '');
      setVoiceResponse(response.data.response || '');
      setAudioUrl(response.data.audio ? `http://localhost:8000/${response.data.audio.replace('/tmp/', '')}` : '');
      setVoiceStatus('Voice response ready');
    } catch (error) {
      setVoiceStatus('Unable to transcribe audio.');
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  };

  const statusLabel = useMemo(() => {
    return backendStatus === 'offline' ? 'Backend Offline' : 'Backend Online';
  }, [backendStatus]);

  return (
    <div style={{ height: '100vh', display: 'flex', flexDirection: 'column', background: '#030712', color: '#f9fafb' }}>
      <header style={{ padding: '1rem 1.25rem', borderBottom: '1px solid #374151', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div style={{ fontSize: '1.1rem', fontWeight: 700 }}>Nova AI</div>
          <div style={{ fontSize: '0.9rem', color: '#9ca3af' }}>Current Model: {selectedModel || 'qwen2.5:7b'}</div>
        </div>
        <div style={{ fontSize: '0.95rem', color: backendStatus === 'offline' ? '#f87171' : '#4ade80' }}>{statusLabel}</div>
      </header>
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <aside style={{ width: '240px', borderRight: '1px solid #374151', padding: '1rem', background: '#111827' }}>
          <div style={{ fontWeight: 600, marginBottom: '1rem' }}>Menu</div>
          <div style={{ display: 'grid', gap: '0.5rem', color: '#d1d5db' }}>
            <div>Chat</div>
            <div>Memory (Coming Soon)</div>
            <div>Documents (Coming Soon)</div>
            <div>Plugins (Coming Soon)</div>
            <div>Settings</div>
          </div>
        </aside>
        <main style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
          <div style={{ flex: 1, overflowY: 'auto', padding: '1rem' }}>
            {messages.map((msg, index) => (
              <MessageBubble key={`${msg.role}-${index}`} message={msg.content} isUser={msg.role === 'user'} />
            ))}
            {isGenerating ? <TypingIndicator /> : null}
            <div ref={bottomRef} />
          </div>
          <div style={{ padding: '0 1rem 1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
              <ModelSelector value={selectedModel} onChange={(event) => setSelectedModel(event.target.value)} options={models} />
              {isGenerating ? <LoadingSpinner /> : null}
            </div>
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: '0.5rem' }}>
              <VoiceButton onStart={handleVoiceToggle} onStop={handleVoiceToggle} isRecording={isRecording} disabled={isGenerating} />
              {isRecording ? <RecordingIndicator duration={recordingDuration} /> : null}
            </div>
            <MessageInput value={input} onChange={(event) => setInput(event.target.value)} onSend={sendMessage} disabled={isGenerating} onKeyDown={handleKeyDown} />
            <ConversationStatus status={voiceStatus} />
            {voiceTranscript || voiceResponse ? <TranscriptView transcript={voiceTranscript} response={voiceResponse} /> : null}
            {audioUrl ? <AudioPlayer audioUrl={audioUrl} onReplay={() => {}} onStop={() => setAudioUrl('')} /> : null}
            <VoiceSettings settings={voiceSettings} onChange={(key, value) => setVoiceSettings((prev) => ({ ...prev, [key]: value }))} />
          </div>
        </main>
      </div>
    </div>
  );
}
