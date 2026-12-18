import { useEffect, useRef } from 'react';
import Icon from '../ui/Icon';

export default function MessageInput({
  value,
  onChange,
  onSend,
  disabled,
  onKeyDown,
  onDocuments,
  actionMode,
  onToggleActionMode,
  voiceControls,
}) {
  const inputRef = useRef(null);

  useEffect(() => {
    const element = inputRef.current;

    if (!element) return;

    element.style.height = 'auto';
    element.style.height =
      `${Math.min(element.scrollHeight, 180)}px`;
  }, [value]);

  return (
    <div className="nova-composer">
      <textarea
        ref={inputRef}
        value={value}
        onChange={onChange}
        onKeyDown={onKeyDown}
        disabled={disabled}
        rows={1}
        maxLength={4000}
        aria-label="Message NOVA"
        placeholder={
          actionMode
            ? 'What would you like NOVA to do?'
            : 'Ask NOVA anything...'
        }
      />

      <div className="nova-composer-bottom">
        <div className="nova-composer-tools">
          <button
            type="button"
            className="nova-tool-button"
            disabled={disabled}
            onClick={onDocuments}
            title="Open PDF documents"
            aria-label="Open PDF documents"
          >
            <Icon name="plus" size={21} />
          </button>

          <button
            type="button"
            className={
              `nova-tool-button ${actionMode ? 'selected' : ''}`
            }
            disabled={disabled}
            aria-pressed={actionMode}
            onClick={onToggleActionMode}
            title="Computer assistance"
          >
            <Icon name="computer" size={18} />
            <span>Computer assistance</span>
          </button>
        </div>

        <div className="nova-composer-right">
          {voiceControls}

        <button
          className="nova-send-button"
          onClick={onSend}
          disabled={disabled || !value.trim()}
          title="Send message"
          aria-label="Send message"
        >
          <Icon name="send" size={21} />
        </button>
        </div>
      </div>
    </div>
  );
}
