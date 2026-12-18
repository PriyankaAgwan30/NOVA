import { useCallback, useState } from 'react';


import Icon from '../components/ui/Icon';
import { useTheme } from '../context/ThemeContext';

import MemoryPage from './MemoryPage';
import SystemPage from './SystemPage';
import PrivacyPage from './PrivacyPage';
import ActionsPage from './ActionsPage';

import '../styles/settings.css';

const sections = [
  ['appearance', 'Appearance'],
  ['history', 'Chat history'],
  ['memory', 'Personalization'],
  ['system', 'AI models'],
  ['privacy', 'Privacy & data'],
  ['actions', 'Computer assistance'],
  ['about', 'About NOVA'],
];

export default function SettingsPage({
  onNavigate,
  onBusyChange,
}) {
  const [section, setSection] = useState('appearance');
  const { theme, toggleTheme } = useTheme();

  const [actionLocked, setActionLocked] = useState(false);

  const handleActionBusy = useCallback(value => {
    setActionLocked(value);
    onBusyChange?.(value);
  }, [onBusyChange]);

  function navigate(page) {
    if (actionLocked) return;
    if (sections.some(([id]) => id === page)) {
      setSection(page);
    } else {
      onNavigate?.(page);
    }
  }

  return (
    <div className="nova-settings">
      <aside className="nova-settings-nav">
        <h2>Settings</h2>

        {sections.map(([id, label]) => (
          <button
            key={id}
            className={section === id ? 'selected' : ''}
            aria-current={section === id ? 'page' : undefined}
            disabled={(actionLocked) && section !== id}
            onClick={() => setSection(id)}
          >
            {label}
          </button>
        ))}
      </aside>

      <div className="nova-settings-content">
        {section === 'appearance' && (
          <section className="nova-settings-panel">
            <h1>Appearance</h1>
            <p>Customize how NOVA looks on your device.</p>

            <div className="nova-setting-row">
              <div>
                <strong>Color theme</strong>
                <p>Choose light or dark appearance.</p>
              </div>

              <div className="nova-theme-options">
                <button
                  aria-pressed={theme === 'light'}
                  className={theme === 'light' ? 'selected' : ''}
                  onClick={() => {
                    if (theme !== 'light') toggleTheme();
                  }}
                >
                  <Icon name="sun" size={18} />
                  Light
                </button>

                <button
                  aria-pressed={theme === 'dark'}
                  className={theme === 'dark' ? 'selected' : ''}
                  onClick={() => {
                    if (theme !== 'dark') toggleTheme();
                  }}
                >
                  <Icon name="moon" size={18} />
                  Dark
                </button>
              </div>
            </div>
          </section>
        )}

        {section === 'history' && (
          <section className="nova-settings-panel">
            <h1>Chat history</h1>

            <p>
              Your conversations are temporary until
              you choose to save them.
            </p>

            <div className="nova-setting-row">
              <div>
                <strong>Conversation saving</strong>
                <p>
                  NOVA asks for your permission before
                  saving a conversation on this device.
                </p>
              </div>
              <strong>Ask every time</strong>
            </div>

            <div className="nova-setting-row">
              <div>
                <strong>Local storage</strong>
                <p>
                  Saved conversations can be opened,
                  renamed or deleted from the chat sidebar.
                </p>
              </div>
            </div>

            <div className="nova-setting-row">
              <div>
                <strong>Personal memories</strong>
                <p>
                  Memory approval is separate from
                  conversation saving.
                </p>
              </div>
            </div>

            <p>
              Conversations that have not been saved may
              be lost if NOVA is forcefully closed or the
              device loses power.
            </p>
          </section>
        )}

        {section === 'memory' && <MemoryPage />}

        {section === 'system' && <SystemPage />}

        {section === 'privacy' && (
          <PrivacyPage onNavigate={navigate} />
        )}

        {section === 'actions' && (
          <ActionsPage onBusyChange={handleActionBusy} />
        )}

        {section === 'about' && (
          <section className="nova-settings-panel">
            <div className="nova-about-brand">
              <Icon name="nova" size={44} />
              <h1>NOVA</h1>
            </div>

            <p>Your personal, on-device AI assistant.</p>

            <div className="nova-setting-row">
              <span>Version</span>
              <strong>1.0.0</strong>
            </div>

            <div className="nova-setting-row">
              <span>AI processing</span>
              <strong>Local device</strong>
            </div>

            <p>
              NOVA is designed to work without an internet
              connection using installed AI models.
            </p>
          </section>
        )}
      </div>
    </div>
  );
}
