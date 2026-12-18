import Icon from './Icon';

const suggestions = [
  {
    title: 'Write',
    icon: 'document',
    prompt: 'Help me write a professional email.',
  },
  {
    title: 'Learn',
    icon: 'chat',
    prompt: 'Explain an interesting scientific concept.',
  },
  {
    title: 'Brainstorm',
    icon: 'nova',
    prompt: 'Help me brainstorm some creative ideas.',
  },
];

export default function WelcomeScreen({
  onPrompt,
  disabled,
}) {
  return (
    <section className="nova-welcome nova-welcome-compact">
      <div className="nova-welcome-symbol">
        <Icon name="nova" size={42} />
      </div>

      <h1>How can I help you?</h1>

      <p>Your personal AI, on your device.</p>

      <div className="nova-quick-prompts">
        {suggestions.map(item => (
          <button
            key={item.title}
            disabled={disabled}
            onClick={() => onPrompt(item.prompt)}
          >
            <Icon name={item.icon} size={16} />
            {item.title}
          </button>
        ))}
      </div>
    </section>
  );
}
