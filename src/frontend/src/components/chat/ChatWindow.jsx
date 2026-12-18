import SettingsPage from '../../pages/SettingsPage';

import Sidebar from '../ui/Sidebar';
import WelcomeScreen from '../ui/WelcomeScreen';
import '../../styles/workspace.css';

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
import { memoryApi } from '../../services/memoryApi';
import { conversationApi } from '../../services/conversationApi';
import ConversationHistory from '../conversation/ConversationHistory';
import SaveConversationDialog from '../conversation/SaveConversationDialog';

const MAX_HISTORY = 8;
const MAX_MESSAGE_LENGTH = 4000;

export default function ChatWindow() {
  const [activePage, setActivePage] = useState('chat');
  const [settingsBusy, setSettingsBusy] = useState(false);

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);


  const [actionMode, setActionMode] = useState(false);

  const [actionPending, setActionPending] = useState(null);
  const [actionResult, setActionResult] = useState(null);
  const [actionBusy, setActionBusy] = useState(false);

  const actionLock = useRef(false);
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [savedMessageCount, setSavedMessageCount] = useState(0);
  const [leaveRequest, setLeaveRequest] = useState(null);
  const [saveBusy, setSaveBusy] = useState(false);
  const [saveError, setSaveError] = useState('');
  const saveLock = useRef(false);
  const saveIdRef = useRef(null);

  const hasUnsavedMessages =
    messages.length > savedMessageCount;
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyMutationBusy, setHistoryMutationBusy] = useState(false);
  const [historyNotice, setHistoryNotice] = useState('');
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
            'AI models are unavailable. Try restarting NOVA.'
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

  async function loadConversation(id) {
    if (
      settingsBusy ||
      actionLock.current ||
      actionPending
    ) return;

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

      setActionMode(false);
      setConversationId(conversation.id);
      setMessages(conversation.messages);
      setInput('');
      setError('');
      setMemoryProposals([]);
      setMemoryNotice('');
      setSavedMessageCount(conversation.messages.length);
      saveIdRef.current = conversation.id;

      if (models.includes(conversation.model)) {
        setSelectedModel(conversation.model);
      } else {
        setHistoryNotice(
          'Previous model unavailable. Using the current local model.'
        );
      }

      setActivePage('chat');
    } catch {
      setHistoryNotice('Unable to open the saved conversation.');
    } finally {
      setHistoryBusy(false);
    }
  }

  function handleConversationDeleted(id) {
    if (id === null || id === conversationId) {
      // Preserve only messages that have not previously been saved.
      setMessages(previous => previous.slice(savedMessageCount));
      setConversationId(null);
      setSavedMessageCount(0);
      saveIdRef.current = null;
      setHistoryNotice('Saved conversation history deleted.');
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

    if (
      !userMessage ||
      leaveRequest ||
      saveLock.current ||
      historyMutationBusy ||
      actionBusy ||
      actionPending ||
      settingsBusy ||
      activePage !== 'chat'
    ) return;

    const actionMatch = userMessage.match(
      /^action\s*:\s*(.+)$/is
    );

    if (actionMode || actionMatch) {
      const command = actionMatch
        ? actionMatch[1]
        : userMessage;
      if (backendStatus !== 'online') {
        setError('NOVA is not ready. Please try again.');
        return;
      }

      if (command.length > 300) {
        setError('Action commands must not exceed 300 characters.');
        return;
      }

      await requestComputerAction(command);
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
      setError('NOVA is not ready. Please try again.');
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
          model: response.data.model || selectedModel,
          memoriesUsed: response.data.memories_used || [],
        },
      ]);

      // Conversation remains in memory until explicitly saved.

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
        setError('The AI model is unavailable. Please try again.');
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
  const resetConversation = () => {
    if (
      settingsBusy ||
      actionLock.current ||
      actionPending
    ) return;

    setActionResult(null);
    if (
      generatingRef.current ||
      voiceBusy ||
      memoryBusy ||
      historyBusy
    ) return;

    setActionMode(false);
    setConversationId(null);
    setSavedMessageCount(0);
    saveIdRef.current = null;
    setActivePage('chat');
    setHistoryNotice('');
    setMessages([]);
    setInput('');
    setError('');
    setMemoryProposals([]);
    setMemoryNotice('');
  };

  function requestLeave(request) {
    if (
      navigationLocked ||
      generatingRef.current ||
      actionLock.current ||
      saveLock.current
    ) return;

    if (hasUnsavedMessages || input.trim()) {
      setSaveError('');
      setLeaveRequest(request);
      return;
    }

    completeLeave(request);
  }

  async function respondToClosure(id, allow) {
    try {
      const accepted = await window.novaLifecycle.respond(
        id,
        allow
      );

      if (!accepted) {
        setHistoryNotice(
          'Closure request expired. Please retry quitting.'
        );
      }
    } catch {
      setHistoryNotice(
        'Unable to complete the closure request.'
      );
    }
  }

  function completeLeave(request) {
    if (request.type === 'new') {
      resetConversation();
    } else if (request.type === 'open') {
      loadConversation(request.id);
    } else if (request.type === 'quit') {
      respondToClosure(request.id, true);
    }
  }

  function startNewChat() {
    requestLeave({ type: 'new' });
  }

  function openConversation(id) {
    if (id === conversationId) {
      setActivePage('chat');
      return;
    }

    requestLeave({ type: 'open', id });
  }

  async function saveAndLeave() {
    if (!leaveRequest || saveLock.current) return;

    if (input.trim()) {
      setSaveError(
        'An unsent message is still in the composer. ' +
        'Cancel and send it first, or choose to leave without saving.'
      );
      return;
    }

    if (!hasUnsavedMessages) {
      setSaveError('There are no new completed messages to save.');
      return;
    }

    saveLock.current = true;
    setSaveBusy(true);
    setSaveError('');

    try {
      const id =
        conversationId ||
        saveIdRef.current ||
        crypto.randomUUID();

      saveIdRef.current = id;

      const model =
        [...messages].reverse().find(
          message => message.role === 'assistant' && message.model
        )?.model || selectedModel;

      if (!model) {
        throw new Error('No model information available.');
      }

      const result = await conversationApi.saveConversation(
        id,
        messages,
        model
      );

      if (result?.saved !== true) {
        throw new Error('Saving was not confirmed.');
      }

      setConversationId(id);
      setSavedMessageCount(messages.length);
      setHistoryRefresh(previous => previous + 1);

      const request = leaveRequest;
      setLeaveRequest(null);
      completeLeave(request);
    } catch {
      setSaveError(
        'Unable to save this conversation. ' +
        'Your messages are still available. Please retry or cancel.'
      );
    } finally {
      saveLock.current = false;
      setSaveBusy(false);
    }
  }

  function discardAndLeave() {
    if (!leaveRequest || saveLock.current) return;

    const request = leaveRequest;
    setLeaveRequest(null);
    setSaveError('');
    completeLeave(request);
  }

  function cancelLeave() {
    if (saveLock.current) return;

    if (leaveRequest?.type === 'quit') {
      respondToClosure(leaveRequest.id, false);
    }

    setLeaveRequest(null);
    setSaveError('');
  }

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


  const navigationLocked =
    !!leaveRequest ||
    saveBusy ||
    settingsBusy ||
    isGenerating ||
    voiceBusy ||
    memoryBusy ||
    historyBusy ||
    historyMutationBusy ||
    actionBusy ||
    !!actionPending;

  useEffect(() => {
    if (!window.novaLifecycle) return;

    return window.novaLifecycle.onClosureRequest(id => {
      if (
        navigationLocked ||
        generatingRef.current ||
        actionLock.current ||
        saveLock.current
      ) {
        respondToClosure(id, false);
        setHistoryNotice(
          'Finish the current operation before quitting NOVA.'
        );
        return;
      }

      requestLeave({ type: 'quit', id });
    });
  });

  const chatDisabled =
    navigationLocked ||
    backendStatus !== 'online' ||
    !selectedModel;

  const pageTitles = {
    chat: 'NOVA',
    documents: 'Documents',
    settings: 'Settings',
  };

  const statusLabel =
    backendStatus === 'online'
      ? 'Ready'
      : backendStatus === 'checking'
        ? 'Starting NOVA...'
        : 'Unavailable';

  return (
    <div className="nova-workspace">
      <SaveConversationDialog
        open={!!leaveRequest}
        busy={saveBusy}
        error={saveError}
        onSave={saveAndLeave}
        onDiscard={discardAndLeave}
        onCancel={cancelLeave}
      />
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        disabled={navigationLocked}
        collapsed={sidebarCollapsed}
        onToggle={() => setSidebarCollapsed(previous => !previous)}
        onNewChat={startNewChat}
      >
        <ConversationHistory
          activeId={conversationId}
          refreshKey={historyRefresh}
          disabled={navigationLocked}
          online={backendStatus === 'online'}
          onOpen={openConversation}
          onDeleted={handleConversationDeleted}
          onBusyChange={setHistoryMutationBusy}
        />
      </Sidebar>

      <div className="nova-main">
        <header className="nova-topbar">
          <div className="nova-header-left">
            <div className="nova-topbar-title">
              {pageTitles[activePage]}
            </div>

            {activePage === 'chat' && (
              <ModelSelector
                value={selectedModel}
                options={models}
                disabled={
                  navigationLocked ||
                  backendStatus !== 'online' ||
                  models.length === 0
                }
                onChange={event =>
                  setSelectedModel(event.target.value)
                }
              />
            )}



          </div>

          <div
            role="status"
            className={`nova-connection ${backendStatus}`}
          >
            <span className="nova-connection-dot" />
            {statusLabel}
          </div>
        </header>

        <div className="nova-page-container">
          {activePage === 'documents' && <DocumentsPage />}
          {activePage === 'settings' && (
            <SettingsPage
              onNavigate={setActivePage}
              onBusyChange={setSettingsBusy}
            />
          )}

          <main
            className="nova-chat"
            style={{
              display: activePage === 'chat' ? 'flex' : 'none',
            }}
          >
            <div className="nova-chat-scroll">
              <div className="nova-chat-content">
                {messages.length === 0 &&
                  !actionPending &&
                  !actionResult &&
                  !actionBusy &&
                  !isGenerating && (
                  <WelcomeScreen
                    disabled={chatDisabled}
                    onPrompt={setInput}
                  />
                )}

                {messages.map((message, index) => (
                  <div key={index}>
                    <MessageBubble
                      message={message.content}
                      isUser={message.role === 'user'}
                    />

                    {message.memoriesUsed?.length > 0 && (
                      <details className="memory-consent">
                        <summary>Saved memory context</summary>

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

                {(actionBusy || isGenerating) && <TypingIndicator />}

                <div ref={bottomRef} />
              </div>
            </div>

            <div className="nova-chat-footer">
              {(error || modelError) && (
                <div role="alert" className="nova-chat-error">
                  {error || modelError}
                </div>
              )}

              <div className="nova-history-status">
                {hasUnsavedMessages
                  ? 'Temporary chat · Not saved yet'
                  : savedMessageCount > 0
                    ? 'Conversation saved locally'
                    : 'Private session · Save only with your permission'}
              </div>

              <MessageInput
                value={input}
                onChange={event =>
                  setInput(event.target.value.slice(0, MAX_MESSAGE_LENGTH))
                }
                onSend={sendMessage}
                disabled={chatDisabled}
                onKeyDown={handleKeyDown}
                onDocuments={() => {
                  if (!navigationLocked) {
                    setActivePage('documents');
                  }
                }}
                actionMode={actionMode}
                onToggleActionMode={() =>
                  setActionMode(previous => !previous)
                }
                voiceControls={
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
                onTranscript={text =>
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
                }
              />

              <div className="nova-chat-disclaimer">
                Local AI · Responses may contain errors.
              </div>
            </div>
          </main>
        </div>
      </div>
    </div>
  );
}
