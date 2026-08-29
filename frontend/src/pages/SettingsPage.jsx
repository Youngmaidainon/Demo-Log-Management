/**
 * SettingsPage — Admin: user management + alert rule administration.
 */
import { useState, useEffect } from 'react';
import client from '../api/client';

export default function SettingsPage() {
  const [users, setUsers] = useState([]);
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showUserModal, setShowUserModal] = useState(false);
  const [showRuleModal, setShowRuleModal] = useState(false);
  const [newUser, setNewUser] = useState({ username: '', password: '', role: 'viewer', tenant: '' });
  const [newRule, setNewRule] = useState({
    name: '', description: '', event_type: '', group_by_field: 'src_ip',
    window_minutes: 5, threshold: 5, severity: 8,
  });

  const fetchData = async () => {
    setLoading(true);
    try {
      const [usersRes, rulesRes] = await Promise.all([
        client.get('/auth/users'),
        client.get('/alerts/rules'),
      ]);
      setUsers(usersRes.data || []);
      setRules(rulesRes.data || []);
    } catch (err) {
      console.error('Settings fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const createUser = async (e) => {
    e.preventDefault();
    try {
      await client.post('/auth/users', newUser);
      setShowUserModal(false);
      setNewUser({ username: '', password: '', role: 'viewer', tenant: '' });
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create user');
    }
  };

  const deleteUser = async (userId, username) => {
    if (!confirm(`Delete user "${username}"?`)) return;
    try {
      await client.delete(`/auth/users/${userId}`);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete user');
    }
  };

  const createRule = async (e) => {
    e.preventDefault();
    try {
      await client.post('/alerts/rules', newRule);
      setShowRuleModal(false);
      setNewRule({
        name: '', description: '', event_type: '', group_by_field: 'src_ip',
        window_minutes: 5, threshold: 5, severity: 8,
      });
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create rule');
    }
  };

  const deleteRule = async (ruleId, ruleName) => {
    if (!confirm(`Delete rule "${ruleName}"?`)) return;
    try {
      await client.delete(`/alerts/rules/${ruleId}`);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete rule');
    }
  };

  const toggleRule = async (ruleId, enabled) => {
    try {
      await client.patch(`/alerts/rules/${ruleId}?enabled=${!enabled}`);
      fetchData();
    } catch (err) {
      console.error('Toggle rule error:', err);
    }
  };

  if (loading) {
    return <div className="loading-container"><div className="spinner"></div></div>;
  }

  return (
    <div className="fade-in">
      {/* User Management */}
      <div className="page-header">
        <div>
          <h2 className="page-title">User Management</h2>
          <p className="page-description">Manage system users and their roles</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowUserModal(true)} id="add-user-btn">
          + Add User
        </button>
      </div>

      <div className="table-container" style={{ marginBottom: 'var(--spacing-2xl)' }}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Username</th>
              <th>Role</th>
              <th>Tenant</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.id}</td>
                <td style={{ fontWeight: 500 }}>{u.username}</td>
                <td>
                  <span className={`badge ${u.role === 'admin' ? 'badge-purple' : 'badge-info'}`}>
                    {u.role}
                  </span>
                </td>
                <td>{u.tenant === '*' ? 'All Tenants' : u.tenant}</td>
                <td>
                  <span className={`badge ${u.is_active ? 'badge-success' : 'badge-danger'}`}>
                    {u.is_active ? 'Active' : 'Disabled'}
                  </span>
                </td>
                <td>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => deleteUser(u.id, u.username)}
                    id={`delete-user-${u.id}`}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Alert Rules */}
      <div className="page-header">
        <div>
          <h2 className="page-title">Alert Rules</h2>
          <p className="page-description">Configure automated alert conditions</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowRuleModal(true)} id="add-rule-btn">
          + Add Rule
        </button>
      </div>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Event Type</th>
              <th>Group By</th>
              <th>Window</th>
              <th>Threshold</th>
              <th>Severity</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.id}>
                <td style={{ fontWeight: 500 }}>{r.name}</td>
                <td><code style={{ color: 'var(--accent-secondary)', fontSize: '0.8rem' }}>{r.event_type}</code></td>
                <td>{r.group_by_field}</td>
                <td>{r.window_minutes} min</td>
                <td>{r.threshold}</td>
                <td>
                  <span className={`badge ${r.severity >= 8 ? 'severity-critical' : r.severity >= 5 ? 'severity-medium' : 'severity-low'}`}>
                    {r.severity}
                  </span>
                </td>
                <td>
                  <button
                    className={`btn btn-sm ${r.enabled ? 'btn-secondary' : 'btn-primary'}`}
                    onClick={() => toggleRule(r.id, r.enabled)}
                    style={{ minWidth: 80 }}
                  >
                    {r.enabled ? 'Enabled' : 'Disabled'}
                  </button>
                </td>
                <td>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => deleteRule(r.id, r.name)}
                    id={`delete-rule-${r.id}`}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Create User Modal */}
      {showUserModal && (
        <div className="modal-overlay" onClick={() => setShowUserModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Create User</h3>
              <button className="modal-close" onClick={() => setShowUserModal(false)}>✕</button>
            </div>
            <form onSubmit={createUser}>
              <div className="modal-body">
                <div className="input-group">
                  <label className="input-label">Username</label>
                  <input className="input" required value={newUser.username}
                    onChange={(e) => setNewUser({ ...newUser, username: e.target.value })} />
                </div>
                <div className="input-group">
                  <label className="input-label">Password</label>
                  <input className="input" type="password" required value={newUser.password}
                    onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} />
                </div>
                <div className="input-group">
                  <label className="input-label">Role</label>
                  <select className="select" value={newUser.role}
                    onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}>
                    <option value="viewer">Viewer</option>
                    <option value="admin">Admin</option>
                  </select>
                </div>
                <div className="input-group">
                  <label className="input-label">Tenant</label>
                  <input className="input" placeholder="e.g., demoA (* for all)"
                    value={newUser.tenant}
                    onChange={(e) => setNewUser({ ...newUser, tenant: e.target.value })} />
                </div>
              </div>
              <div className="modal-footer">
                <button className="btn btn-secondary" type="button" onClick={() => setShowUserModal(false)}>Cancel</button>
                <button className="btn btn-primary" type="submit" id="create-user-submit">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Create Rule Modal */}
      {showRuleModal && (
        <div className="modal-overlay" onClick={() => setShowRuleModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3 className="modal-title">Create Alert Rule</h3>
              <button className="modal-close" onClick={() => setShowRuleModal(false)}>✕</button>
            </div>
            <form onSubmit={createRule}>
              <div className="modal-body">
                <div className="input-group">
                  <label className="input-label">Rule Name</label>
                  <input className="input" required value={newRule.name}
                    onChange={(e) => setNewRule({ ...newRule, name: e.target.value })} />
                </div>
                <div className="input-group">
                  <label className="input-label">Description</label>
                  <input className="input" value={newRule.description}
                    onChange={(e) => setNewRule({ ...newRule, description: e.target.value })} />
                </div>
                <div className="input-group">
                  <label className="input-label">Event Type (e.g., login_failed)</label>
                  <input className="input" required value={newRule.event_type}
                    onChange={(e) => setNewRule({ ...newRule, event_type: e.target.value })} />
                </div>
                <div className="input-group">
                  <label className="input-label">Group By Field</label>
                  <select className="select" value={newRule.group_by_field}
                    onChange={(e) => setNewRule({ ...newRule, group_by_field: e.target.value })}>
                    <option value="src_ip">Source IP</option>
                    <option value="user">User</option>
                    <option value="host">Host</option>
                    <option value="dst_ip">Destination IP</option>
                  </select>
                </div>
                <div style={{ display: 'flex', gap: 12 }}>
                  <div className="input-group" style={{ flex: 1 }}>
                    <label className="input-label">Window (min)</label>
                    <input className="input" type="number" min="1" max="60"
                      value={newRule.window_minutes}
                      onChange={(e) => setNewRule({ ...newRule, window_minutes: parseInt(e.target.value) })} />
                  </div>
                  <div className="input-group" style={{ flex: 1 }}>
                    <label className="input-label">Threshold</label>
                    <input className="input" type="number" min="1"
                      value={newRule.threshold}
                      onChange={(e) => setNewRule({ ...newRule, threshold: parseInt(e.target.value) })} />
                  </div>
                  <div className="input-group" style={{ flex: 1 }}>
                    <label className="input-label">Severity (0-10)</label>
                    <input className="input" type="number" min="0" max="10"
                      value={newRule.severity}
                      onChange={(e) => setNewRule({ ...newRule, severity: parseInt(e.target.value) })} />
                  </div>
                </div>
              </div>
              <div className="modal-footer">
                <button className="btn btn-secondary" type="button" onClick={() => setShowRuleModal(false)}>Cancel</button>
                <button className="btn btn-primary" type="submit" id="create-rule-submit">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
