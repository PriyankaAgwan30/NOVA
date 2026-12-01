
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

export default function MessageBubble({ message, isUser }) {
  return (
    <div
      style={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        marginBottom: '0.75rem',
      }}
    >
      <div
        style={{
          maxWidth: '80%',
          minWidth: 0,
          padding: '0.9rem 1rem',
          borderRadius: '16px',
          background: isUser ? '#2563eb' : '#1f2937',
          color: '#f9fafb',
          overflowWrap: 'anywhere',
          whiteSpace: 'pre-wrap',
        }}
      >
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
    </div>
  );
}
