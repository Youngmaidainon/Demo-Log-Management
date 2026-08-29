/**
 * Layout — Sidebar navigation + top bar shell.
 */
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout() {
  const { user, logout, isAdmin } = useAuth();
  const location = useLocation();

  const pageTitle = {
    '/': 'Dashboard',
    '/logs': 'Log Explorer',
    '/alerts': 'Alerts',
    '/settings': 'Settings',
  }[location.pathname] || 'Dashboard';

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="sidebar-logo">LM</div>
          <div>
            <div className="sidebar-title">Demo Log Management</div>
            <div className="sidebar-subtitle">SIEM Platform</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div className="sidebar-section-label">Main</div>
          <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} end>
            <span className="nav-icon">📊</span>
            Dashboard
          </NavLink>
          <NavLink to="/logs" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">📋</span>
            Log Explorer
          </NavLink>
          <NavLink to="/alerts" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <span className="nav-icon">🔔</span>
            Alerts
          </NavLink>

          {isAdmin && (
            <>
              <div className="sidebar-section-label">Admin</div>
              <NavLink to="/settings" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <span className="nav-icon">⚙️</span>
                Settings
              </NavLink>
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="user-badge">
            <div className="user-avatar">
              {user?.username?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div className="user-info">
              <div className="user-name">{user?.username}</div>
              <div className="user-role">{user?.role} · {user?.tenant === '*' ? 'All tenants' : user?.tenant}</div>
            </div>
          </div>
          <button className="logout-btn" onClick={logout} style={{ width: '100%', marginTop: 8 }}>
            ↪ Sign Out
          </button>
        </div>
      </aside>

      {/* Top Bar */}
      <div className="topbar">
        <div className="topbar-title">{pageTitle}</div>
        <div className="topbar-actions">
          <span style={{ fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>
            {new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}
          </span>
        </div>
      </div>

      {/* Page Content */}
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
