import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import Icon from '../ui/Icon';

export default function MessageBubble({ message, isUser }) {
  const [copyStatus, setCopyStatus] = useState('');

  async function copyMessage() {
    try {
      await navigator.clipboard.writeText(message);
      setCopyStatus('Copied');
    } catch {
      setCopyStatus('Copy unavailable');
    }
  }

  return (
    <article className={
      `nova-message ${isUser ? 'user' : 'assistant'}`
    }>
      {!isUser && (
        <div className="nova-message-avatar">
          <Icon name="nova" size={19} />
        </div>
      )}

      <div className="nova-message-body">
        {!isUser && (
          <div className="nova-message-author">NOVA</div>
        )}

        <div className="nova-message-text">
          {isUser ? (
            message
          ) : (
            <ReactMarkdown
              skipHtml
              components={{
                img({ alt }) {
                  return (
                    <span>
                      [External image blocked: {alt || 'image'}]
                    </span>
                  );
                },

                a({ children }) {
                  return <span>{children}</span>;
                },

                code({ className, children }) {
                  const match = /language-(\w+)/.exec(
                    className || ''
                  );

                  return match ? (
                    <SyntaxHighlighter
                      style={oneDark}
                      language={match[1]}
                      PreTag="div"
                    >
                      {String(children).replace(/\n$/, '')}
                    </SyntaxHighlighter>
                  ) : (
                    <code className={className}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {message}
            </ReactMarkdown>
          )}
        </div>

        {!isUser && (
          <div className="nova-message-actions">
            <button
              className="nova-icon-button"
              onClick={copyMessage}
              title="Copy response"
              aria-label="Copy response"
            >
              <Icon
                name={copyStatus === 'Copied' ? 'check' : 'copy'}
                size={16}
              />
            </button>

            <span role="status">{copyStatus}</span>
          </div>
        )}
      </div>
    </article>
  );
}
