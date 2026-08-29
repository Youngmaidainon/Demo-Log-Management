/**
 * LogExplorerPage — searchable log table with pagination and expandable rows.
 */
import React, { useState, useEffect } from 'react';
import client from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function LogExplorerPage() {
  const { user } = useAuth();
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(50);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState(null);
  const [filters, setFilters] = useState({
    tenant: user?.role === 'viewer' ? user?.tenant : '',
    source: '',
    event_type: '',
    src_ip: '',
    user: '',
    q: '',
    from: '',
    to: '',
  });

  const fetchLogs = async (p = page) => {
    setLoading(true);
    try {
      const params = { page: p, page_size: pageSize };
      Object.entries(filters).forEach(([key, value]) => {
        if (value) params[key] = value;
      });
      const res = await client.get('/logs', { params });
      setLogs(res.data.results || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      console.error('Log fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchLogs(); }, [page]);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(1);
    fetchLogs(1);
  };

  const getSeverityClass = (sev) => {
    if (sev >= 8) return 'severity-critical';
    if (sev >= 6) return 'severity-high';
    if (sev >= 4) return 'severity-medium';
    if (sev >= 2) return 'severity-low';
    return 'severity-info';
  };

  const getSourceBadge = (source) => {
    const map = {
      firewall: 'badge-danger',
      network: 'badge-info',
      api: 'badge-purple',
      crowdstrike: 'badge-warning',
      aws: 'badge-info',
      m365: 'badge-info',
      ad: 'badge-warning',
    };
    return map[source] || 'badge-neutral';
  };

  const totalPages = Math.ceil(total / pageSize);

  return (
    <div className="fade-in">
      {/* Search/Filter Bar */}
      <form className="filter-bar" onSubmit={handleSearch}>
        <input
          className="input"
          placeholder="🔍 Full-text search..."
          value={filters.q}
          onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          style={{ minWidth: 200 }}
        />
        {user?.role === 'admin' && (
          <input
            className="input"
            placeholder="Tenant"
            value={filters.tenant}
            onChange={(e) => setFilters({ ...filters, tenant: e.target.value })}
          />
        )}
        <select
          className="select"
          value={filters.source}
          onChange={(e) => setFilters({ ...filters, source: e.target.value })}
        >
          <option value="">All Sources</option>
          <option value="firewall">Firewall</option>
          <option value="network">Network</option>
          <option value="api">API</option>
          <option value="crowdstrike">CrowdStrike</option>
          <option value="aws">AWS</option>
          <option value="m365">M365</option>
          <option value="ad">AD/Windows</option>
        </select>
        <input
          className="input"
          placeholder="Source IP"
          value={filters.src_ip}
          onChange={(e) => setFilters({ ...filters, src_ip: e.target.value })}
        />
        <input
          className="input"
          placeholder="User"
          value={filters.user}
          onChange={(e) => setFilters({ ...filters, user: e.target.value })}
        />
        <input
          className="input"
          type="datetime-local"
          value={filters.from}
          onChange={(e) => setFilters({ ...filters, from: e.target.value })}
        />
        <input
          className="input"
          type="datetime-local"
          value={filters.to}
          onChange={(e) => setFilters({ ...filters, to: e.target.value })}
        />
        <button className="btn btn-primary" type="submit" id="log-search-btn">Search</button>
      </form>

      {/* Results Count */}
      <div style={{ marginBottom: 12, fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>
        {total.toLocaleString()} results found
      </div>

      {/* Log Table */}
      {loading ? (
        <div className="loading-container"><div className="spinner"></div></div>
      ) : (
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th></th>
                <th>Timestamp</th>
                <th>Tenant</th>
                <th>Source</th>
                <th>Event Type</th>
                <th>Severity</th>
                <th>Action</th>
                <th>Source IP</th>
                <th>User</th>
                <th>Host</th>
              </tr>
            </thead>
            <tbody>
              {logs.length === 0 ? (
                <tr>
                  <td colSpan={10}>
                    <div className="empty-state">
                      <div className="empty-icon">📭</div>
                      <div className="empty-text">No logs found</div>
                    </div>
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <React.Fragment key={log.id}>
                    <tr
                      style={{ cursor: 'pointer' }}
                      onClick={() => setExpandedId(expandedId === log.id ? null : log.id)}
                      className={expandedId === log.id ? 'expanded-row' : ''}
                    >
                      <td>{expandedId === log.id ? '▼' : '▶'}</td>
                      <td>{new Date(log.timestamp).toLocaleString()}</td>
                      <td><span className="badge badge-neutral">{log.tenant}</span></td>
                      <td><span className={`badge ${getSourceBadge(log.source)}`}>{log.source}</span></td>
                      <td>{log.event_type || '—'}</td>
                      <td><span className={`badge ${getSeverityClass(log.severity)}`}>{log.severity}</span></td>
                      <td>{log.action || '—'}</td>
                      <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>{log.src_ip || '—'}</td>
                      <td>{log.user || '—'}</td>
                      <td>{log.host || '—'}</td>
                    </tr>
                    {expandedId === log.id && (
                      <tr className="expanded-row">
                        <td colSpan={10}>
                          <div className="expanded-content">
                            {JSON.stringify(log.raw || log, null, 2)}
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="pagination">
          <button
            className="btn btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            ← Prev
          </button>
          <span className="pagination-info">
            Page {page} of {totalPages}
          </span>
          <button
            className="btn btn-secondary btn-sm"
            disabled={page >= totalPages}
            onClick={() => setPage(page + 1)}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
