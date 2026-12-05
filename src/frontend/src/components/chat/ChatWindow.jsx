
import ActionApproval from '../actions/ActionApproval';
import ActionResult from '../actions/ActionResult';
import {
  proposeAction,
  confirmAction,
} from '../../services/actionApi';

import { useEffect, useRef, useState } from 'react';

import api from '../../services/api';
import { useBackendStatus } from '../../hooks/useBackendStatus';

import MessageBubble from './MessageBubble';
import MessageInput from './MessageInput';
import ModelSelector from './ModelSelector';
import TypingIndicator from './TypingIndicator';
import VoiceControls from '../voice/VoiceControls';
import DocumentsPage from '../../pages/DocumentsPage';
import ActionsPage from '../../pages/ActionsPage';
import SystemPage from '../../pages/SystemPage';
import MemoryPage from '../../pages/MemoryPage';
import PrivacyPage from '../../pages/PrivacyPage';
import { memoryApi } from '../../services/memoryApi';
import { conversationApi } from '../../services/conversationApi';
import ConversationHistory from '../conversation/ConversationHistory';

const MAX_HISTORY = 8;
const MAX_MESSAGE_LENGTH = 4000;

export default function ChatWindow() {
  const [activePage, setActivePage] = useState('chat');

  const [actionPending, setActionPending] = useState(null);
  const [actionResult, setActionResult] = useState(null);
  const [actionBusy, setActionBusy] = useState(false);

  const actionLock = useRef(false);
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [historyEnabled, setHistoryEnabled] = useState(false);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyNotice, setHistoryNotice] = useState('');
  const [detached, setDetached] = useState(false);
  const [input, setInput] = useState('');
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState('');
  const [voiceBusy, setVoiceBusy] = useState(false);
  const [modelError, setModelError] = useState('');
  const [memoryProposals, setMemoryProposals] = useState([]);
  const [memoryBusy, setMemoryBusy] = useState(false);
  const [memoryNotice, setMemoryNotice] = useState('');

  const { status: backendStatus } = useBackendStatus();

  const bottomRef = useRef(null);
  const generatingRef = useRef(false);

  // Automatically scroll to the latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth',
    });
  }, [messages, isGenerating]);

  // Load locally installed models
  useEffect(() => {
    if (backendStatus !== 'online') return;

    let active = true;

    const fetchModels = async () => {
      try {
        const response = await api.get('/system/models', {
          timeout: 5000,
        });

        if (!active) return;

        const modelData = response.data.data;

        const availableModels = modelData.models
          .filter(model => model.suitable)
          .map(model => model.name);

        const recommendedModel =
          modelData.selected_model;

        setModels(availableModels);
        setModelError('');

        setSelectedModel((previous) => {
          if (availableModels.includes(previous)) {
            return previous;
          }

          if (availableModels.includes(recommendedModel)) {
            return recommendedModel;
          }

          return availableModels[0] || '';
        });
      } catch {
        if (active) {
          setModels([]);
          setSelectedModel('');
          setModelError(
            'Unable to load local models. Check Ollama.'
          );
        }
      }
    };

    fetchModels();

    const interval = window.setInterval(fetchModels, 10000);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [backendStatus]);

  async function approveMemory(proposal, index) {
    if (memoryBusy) return;

    setMemoryBusy(true);

    try {
      await memoryApi.create(proposal);

      setMemoryProposals(previous =>
        previous.filter((_, i) => i !== index)
      );

      setMemoryNotice('Memory saved locally.');
    } catch {
      setMemoryNotice('Unable to save memory.');
    } finally {
      setMemoryBusy(false);
    }
  }

  async function openConversation(id) {
    if (actionLock.current || actionPending) return;

    setActionResult(null);
    if (
      generatingRef.current ||
      voiceBusy ||
      memoryBusy ||
      historyBusy
    ) return;

    setHistoryBusy(true);
    setHistoryNotice('');

    try {
      const conversation = await conversationApi.get(id);

      setConversationId(conversation.id);
      setMessages(conversation.messages);
      setInput('');
      setError('');
      setMemoryProposals([]);
      setMemoryNotice('');
      setDetached(false);

      if (models.includes(conversation.model)) {
        setSelectedModel(conversation.model);
      } else {
        setHistoryNotice(
          'Previous model unavailable. Using the current local model.'
        );
      }

      setActivePage('chat');
    } finally {
      setHistoryBusy(false);
    }
  }

  function handleConversationDeleted(id) {
    if (id === null || id === conversationId) {
      startNewChat();
    }
  }

  async function requestComputerAction(command) {
    if (
      actionLock.current ||
      actionPending ||
      generatingRef.current ||
      voiceBusy ||
      memoryBusy ||
      historyBusy
    ) return;

    actionLock.current = true;
    setActionBusy(true);
    setActionResult(null);
    setError('');

    try {
      const result = await proposeAction(command);

      if (result.status === 'awaiting_confirmation') {
        setActionPending(result);
      } else {
        setActionResult(result);
      }

      setInput('');
    } catch {
      setError('Unable to prepare computer action.');
    } finally {
      actionLock.current = false;
      setActionBusy(false);
    }
  }

  async function respondToComputerAction(approved) {
    if (!actionPending || actionLock.current) return;

    actionLock.current = true;
    setActionBusy(true);

    try {
      const result = await confirmAction(
        actionPending.action_id,
        approved
      );

      setActionResult(result);
    } catch {
      setError(
        'Action result unavailable. Check local action history.'
      );
    } finally {
      setActionPending(null);
      actionLock.current = false;
      setActionBusy(false);
    }
  }

  // Send message with conversation history
  const sendMessage = async () => {
    const userMessage = input.trim();

    if (actionBusy || actionPending) return;

    const actionMatch = userMessage.match(
      /^action\s*:\s*(.+)$/is
    );

    if (actionMatch) {
      if (backendStatus !== 'online') {
        setError('Nova backend is unavailable.');
        return;
      }

      if (actionMatch[1].length > 300) {
        setError('Action commands must not exceed 300 characters.');
        return;
      }

      await requestComputerAction(actionMatch[1]);
      return;
    }

    if (
      !userMessage ||
      generatingRef.current ||
      voiceBusy ||
      memoryBusy ||
      historyBusy
    ) return;

    if (userMessage.length > MAX_MESSAGE_LENGTH) {
      setError('Message must not exceed 4000 characters.');
      return;
    }

    if (backendStatus !== 'online') {
      setError('Nova backend is unavailable.');
      return;
    }

    if (!selectedModel) {
      setError('Please select an installed local model.');
      return;
    }

    generatingRef.current = true;
    setIsGenerating(true);
    setError('');

    setMemoryNotice('');
    setHistoryNotice('');

    const previousMessages = [...messages];

    const history = previousMessages
      .slice(-MAX_HISTORY)
      .map((message) => ({
        role: message.role,
        content: message.content.slice(0, MAX_MESSAGE_LENGTH),
      }));

    setMessages([
      ...previousMessages,
      {
        role: 'user',
        content: userMessage,
      },
    ]);

    setInput('');

    try {
      const response = await api.post('/chat', {
        message: userMessage,
        model: selectedModel,
        history: history,
      });

      if (!response.data.success || !response.data.response) {
        throw new Error('Invalid response from backend.');
      }

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: response.data.response,
          memoriesUsed: response.data.memories_used || [],
        },
      ]);

      if (historyEnabled && !detached) {
        try {
          const result = await conversationApi.saveTurn(
            conversationId,
            userMessage,
            response.data.response,
            response.data.model || selectedModel
          );

          if (result.saved) {
            setConversationId(result.conversation.id);
            setHistoryRefresh(previous => previous + 1);
          } else {
            setDetached(true);
            setHistoryNotice(
              'History is disabled. This chat is no longer being saved.'
            );
          }
        } catch {
          setDetached(true);
          setHistoryNotice(
            'Response generated, but saving failed. Start a new chat to resume saving.'
          );
        }
      } else {
        setDetached(true);
      }

      try {
        const proposals = await memoryApi.propose(userMessage);

        setMemoryProposals(previous => [
          ...previous,
          ...proposals,
        ]);
      } catch {
        setMemoryNotice('Memory suggestions are unavailable.');
      }
    } catch (err) {
      const status = err.response?.status;
      const detail = err.response?.data?.detail;

      if (status === 422) {
        setError('Invalid message or conversation history.');
      } else if (status === 503) {
        setError('Local Ollama server is unavailable.');
      } else if (
        status === 504 ||
        err.code === 'ECONNABORTED'
      ) {
        setError('The local model took too long to respond.');
      } else if (typeof detail === 'string') {
        setError(detail);
      } else {
        setError('Unable to generate a response. Please retry.');
      }

      // Restore the question so the user can retry
      setMessages(previousMessages);
      setInput(userMessage);
    } finally {
      generatingRef.current = false;
      setIsGenerating(false);
    }
  };

  // Reset current conversation
  const startNewChat = () => {
    if (actionLock.current || actionPending) return;

    setActionResult(null);
    if (
      generatingRef.current ||
      voiceBusy ||
      memoryBusy ||
      historyBusy
    ) return;

    setConversationId(null);
    setDetached(false);
    setHistoryNotice('');
    setMessages([]);
    setInput('');
    setError('');
    setMemoryProposals([]);
    setMemoryNotice('');
  };

  const handleKeyDown = (event) => {
    if (
      event.key === 'Enter' &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      sendMessage();
    }
  };

  const statusLabel =
    backendStatus === 'online'
      ? 'Backend Online'
      : backendStatus === 'checking'
        ? 'Connecting...'
        : 'Backend Offline';

  const statusColor =
    backendStatus === 'online'
      ? '#4ade80'
      : backendStatus === 'checking'
        ? '#fbbf24'
        : '#f87171';

  return (
    <div
      style={{
        height: '100vh',
        display: 'flex',
        flexDirection: 'column',
        background: '#030712',
        color: '#f9fafb',
        fontFamily: 'system-ui, sans-serif',
      }}
    >
      {/* Header */}
      <header
        style={{
          padding: '1rem 1.25rem',
          borderBottom: '1px solid #374151',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div>
          <div style={{ fontSize: '1.3rem', fontWeight: 700 }}>
            Nova AI
          </div>

          <div style={{ color: '#9ca3af', fontSize: '0.85rem' }}>
            Local AI · Privacy-first workspace
          </div>
        </div>

        <div style={{ color: statusColor }}>
          {statusLabel}
        </div>
      </header>

      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>

        {/* Sidebar */}
        <aside
          style={{
            width: '220px',
            flexShrink: 0,
            padding: '1rem',
            background: '#111827',
            borderRight: '1px solid #374151',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.75rem',
            overflowY: 'auto',
          }}
        >
          <button
            onClick={() => {
              startNewChat();
              setActivePage('chat');
            }}
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              background: '#2563eb',
              color: '#ffffff',
              border: 'none',
              cursor: isGenerating ? 'not-allowed' : 'pointer',
              fontWeight: 600,
            }}
          >
            + New Chat
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('chat')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'chat'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            Chat
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('documents')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'documents'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            Documents
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('actions')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'actions'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            Computer Control
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('system')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'system'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            System & Models
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('memory')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'memory'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            Memory
          </button>

          <button
            disabled={isGenerating || voiceBusy || memoryBusy || historyBusy || actionBusy || !!actionPending}
            onClick={() => setActivePage('privacy')}
            style={{
              padding: '0.8rem',
              borderRadius: '8px',
              border: 'none',
              textAlign: 'left',
              color: '#f9fafb',
              cursor: 'pointer',
              background:
                activePage === 'privacy'
                  ? '#1f2937'
                  : 'transparent',
            }}
          >
            Privacy & Security
          </button>

          <ConversationHistory
            activeId={conversationId}
            refreshKey={historyRefresh}
            disabled={
              isGenerating ||
              actionBusy ||
              !!actionPending ||
              voiceBusy ||
              memoryBusy ||
              historyBusy
            }
            online={backendStatus === 'online'}
            onOpen={openConversation}
            onDeleted={handleConversationDeleted}
            onSettingsChanged={setHistoryEnabled}
          />

          <div
            style={{
              marginTop: 'auto',
              color: '#9ca3af',
              fontSize: '0.8rem',
            }}
          >
            Local language model
          </div>
        </aside>

        {/* Documents workspace */}
        {activePage === 'documents' && (
          <DocumentsPage />
        )}

        {activePage === 'actions' && (
          <ActionsPage />
        )}

        {activePage === 'system' && (
          <SystemPage />
        )}

        {activePage === 'memory' && (
          <MemoryPage />
        )}

        {activePage === 'privacy' && (
          <PrivacyPage onNavigate={setActivePage} />
        )}

        {/* Main chat area */}
        <main
          style={{
            flex: 1,
            minWidth: 0,
            display:
              activePage === 'chat' ? 'flex' : 'none',
            flexDirection: 'column',
          }}
        >
          <div
            style={{
              padding: '0.75rem 1rem',
              borderBottom: '1px solid #374151',
              display: 'flex',
              alignItems: 'center',
              gap: '1rem',
            }}
          >
            <span style={{ color: '#9ca3af' }}>Local model:</span>

            <ModelSelector
              value={selectedModel}
              options={models}
              disabled={isGenerating || voiceBusy || historyBusy || models.length === 0}
              onChange={(event) =>
                setSelectedModel(event.target.value)
              }
            />
          </div>

          <div
            style={{
              flex: 1,
              overflowY: 'auto',
              padding: '1.25rem',
            }}
          >
            {messages.length === 0 && (
              <div
                style={{
                  textAlign: 'center',
                  marginTop: '12vh',
                  color: '#d1d5db',
                }}
              >
                <h1 style={{ color: '#f9fafb' }}>
                  Welcome to Nova
                </h1>

                <p>Your personal local AI assistant.</p>
                <p>How can I help you today?</p>
              </div>
            )}

            {messages.map((message, index) => (
              <div key={index}>
                <MessageBubble
                  message={message.content}
                  isUser={message.role === 'user'}
                />

                {message.memoriesUsed?.length > 0 && (
                  <details className="memory-consent">
                    <summary>
                      Saved memory context
                    </summary>
                    {message.memoriesUsed.map(memory => (
                      <p key={`${memory.memory_type}:${memory.id}`}>
                        {memory.text}
                      </p>
                    ))}
                  </details>
                )}
              </div>
            ))}

            {memoryProposals.map((proposal, index) => (
              <div
                className="memory-consent"
                key={`${proposal.text}:${index}`}
              >
                <strong>Save this memory?</strong>
                <p>{proposal.text}</p>

                <div className="memory-row">
                  <button
                    disabled={memoryBusy || isGenerating}
                    className="memory-primary"
                    onClick={() => approveMemory(proposal, index)}
                  >
                    Save memory
                  </button>

                  <button
                    disabled={memoryBusy}
                    onClick={() => setMemoryProposals(previous =>
                      previous.filter((_, i) => i !== index)
                    )}
                  >
                    Don't save
                  </button>
                </div>
              </div>
            ))}

            {memoryNotice && (
              <p role="status" className="memory-muted">
                {memoryNotice}
              </p>
            )}

            {historyNotice && (
              <p role="status" className="memory-muted">
                {historyNotice}
              </p>
            )}

            <ActionApproval
              pending={actionPending}
              busy={actionBusy}
              onRespond={respondToComputerAction}
            />

            <ActionResult result={actionResult} />

            {actionBusy && <TypingIndicator />}

            {isGenerating && <TypingIndicator />}

            <div ref={bottomRef} />
          </div>

          {(error || modelError) && (
            <div
              role="alert"
              style={{
                margin: '0.5rem 1rem',
                padding: '0.75rem',
                background: '#450a0a',
                border: '1px solid #991b1b',
                borderRadius: '8px',
                color: '#fecaca',
              }}
            >
              {error || modelError}
            </div>
          )}

          <div style={{
            padding: '4px 16px',
            color: '#9ca3af',
            fontSize: '12px',
          }}>
            {historyEnabled && !detached
              ? 'Chat history: saved locally'
              : 'Chat history: not saving this session'}
          </div>

          <VoiceControls
            disabled={
              isGenerating ||
              actionBusy ||
              !!actionPending ||
              historyBusy ||
              memoryBusy ||
              backendStatus !== 'online' ||
              activePage !== 'chat'
            }
            onTranscript={(text) =>
              setInput(previous =>
                [previous, text]
                  .filter(Boolean)
                  .join(' ')
                  .slice(0, MAX_MESSAGE_LENGTH)
              )
            }
            lastResponse={
              [...messages].reverse().find(
                message => message.role === 'assistant'
              )?.content || ''
            }
            onBusyChange={setVoiceBusy}
          />

          <MessageInput
            value={input}
            onChange={(event) =>
              setInput(event.target.value.slice(0, MAX_MESSAGE_LENGTH))
            }
            onSend={sendMessage}
            disabled={
              isGenerating ||
              actionBusy ||
              !!actionPending ||
              voiceBusy ||
              historyBusy ||
              memoryBusy ||
              backendStatus !== 'online' ||
              !selectedModel
            }
            onKeyDown={handleKeyDown}
          />

          <div
            style={{
              textAlign: 'center',
              color: '#6b7280',
              fontSize: '0.75rem',
              paddingBottom: '0.75rem',
            }}
          >
            Nova uses a local AI model. Responses may contain errors.
          </div>
        </main>
      </div>
    </div>
  );
}
