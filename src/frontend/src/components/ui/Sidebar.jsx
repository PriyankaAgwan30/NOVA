import Icon from './Icon';

const navigation = [
  ['chat', 'chat', 'Chat'],
  ['documents', 'document', 'Documents'],
];

export default function Sidebar({
  activePage,
  onNavigate,
  onNewChat,
  disabled,
  collapsed,
  onToggle,
  children,
}) {
  return (
    <aside className={
      `nova-sidebar ${collapsed ? 'collapsed' : ''}`
    }>
      <div className="nova-brand">
        <div className="nova-brand-mark">
          <Icon name="nova" size={25} />
        </div>

        {!collapsed && (
          <span className="nova-brand-name">NOVA</span>
        )}

        <button
          className="nova-icon-button"
          onClick={onToggle}
          aria-label={
            collapsed ? 'Expand sidebar' : 'Collapse sidebar'
          }
          title={
            collapsed ? 'Expand sidebar' : 'Collapse sidebar'
          }
        >
          <Icon name="sidebar" size={18} />
        </button>
      </div>

      <button
        className="nova-new-chat"
        disabled={disabled}
        onClick={onNewChat}
        title="New chat"
        aria-label="New chat"
      >
        <Icon name="plus" size={19} />
        {!collapsed && <span>New chat</span>}
      </button>

      <nav className="nova-navigation" aria-label="Workspace">
        {navigation.map(([page, icon, label]) => (
          <button
            key={page}
            className={
              `nova-nav-item ${activePage === page ? 'active' : ''}`
            }
            disabled={disabled}
            onClick={() => onNavigate(page)}
            title={label}
            aria-label={label}
            aria-current={
              activePage === page ? 'page' : undefined
            }
          >
            <Icon name={icon} size={19} />
            {!collapsed && <span>{label}</span>}
          </button>
        ))}
      </nav>

      <div
        className="nova-sidebar-history"
        hidden={collapsed}
      >
        {children}
      </div>

      <div className="nova-sidebar-bottom">
        <button
          className={
            `nova-nav-item ${activePage === 'settings' ? 'active' : ''}`
          }
          disabled={disabled}
          onClick={() => onNavigate('settings')}
          title="Settings"
          aria-label="Settings"
          aria-current={
            activePage === 'settings' ? 'page' : undefined
          }
        >
          <Icon name="system" size={19} />
          {!collapsed && <span>Settings</span>}
        </button>
      </div>
    </aside>
  );
}
