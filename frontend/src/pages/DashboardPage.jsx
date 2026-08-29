/**
 * DashboardPage — Timeline chart, Top-N widgets, filter bar.
 */
import { useState, useEffect } from 'react';
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from 'recharts';
import client from '../api/client';
import { useAuth } from '../context/AuthContext';

const COLORS = ['#6366f1', '#8b5cf6', '#a78bfa', '#22d3ee', '#3b82f6',
                '#22c55e', '#f59e0b', '#ef4444', '#ec4899', '#14b8a6'];

import IngestionHealthPanel from '../components/IngestionHealthPanel';

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    tenant: user?.role === 'viewer' ? user?.tenant : '',
    source: '',
    from: '',
    to: '',
  });

  const fetchData = async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.tenant) params.tenant = filters.tenant;
      if (filters.source) params.source = filters.source;
      if (filters.from) params.from = filters.from;
      if (filters.to) params.to = filters.to;

      const [summaryRes, timelineRes] = await Promise.all([
        client.get('/stats/summary', { params }),
        client.get('/stats/timeline', { params: { ...params, interval: '1h' } }),
      ]);

      setSummary(summaryRes.data);
      setTimeline(timelineRes.data.data || []);
    } catch (err) {
      console.error('Dashboard fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // Auto-refresh every 30s
    return () => clearInterval(interval);
  }, [filters.tenant, filters.source]);

  const handleFilter = () => fetchData();

  const formatTime = (ts) => {
    if (!ts) return '';
    const d = new Date(ts);
    return d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
  };

  if (loading && !summary) {
    return <div className="loading-container"><div className="spinner"></div></div>;
  }

  return (
    <div className="fade-in">
      {user?.role === 'admin' && <IngestionHealthPanel />}
      
      {/* Filter Bar */}
      <div className="filter-bar">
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
        <button className="btn btn-primary" onClick={handleFilter} id="dashboard-filter-btn">
          Apply
        </button>
      </div>

      {/* Stat Cards */}
      <div className="stats-grid">
        <div className="card stat-card">
          <div className="stat-icon blue">📊</div>
          <div className="card-title">Total Events</div>
          <div className="card-value">{(summary?.total_events || 0).toLocaleString()}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-icon green">🌐</div>
          <div className="card-title">Unique IPs</div>
          <div className="card-value">{(summary?.unique_ips || 0).toLocaleString()}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-icon amber">📁</div>
          <div className="card-title">Sources</div>
          <div className="card-value">{summary?.unique_sources || 0}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-icon red">⚠️</div>
          <div className="card-title">Event Types</div>
          <div className="card-value">{summary?.unique_event_types || 0}</div>
        </div>
      </div>

      {/* Timeline Chart */}
      <div className="card chart-full" style={{ marginBottom: 'var(--spacing-lg)' }}>
        <div className="card-header">
          <div className="card-title">Event Timeline</div>
        </div>
        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={timeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
              <XAxis dataKey="timestamp" tickFormatter={formatTime} stroke="#64748b" fontSize={11} />
              <YAxis stroke="#64748b" fontSize={11} />
              <Tooltip
                contentStyle={{
                  background: '#111827', border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: 10, fontSize: 12,
                }}
                labelFormatter={formatTime}
              />
              <Line
                type="monotone" dataKey="count" stroke="#6366f1"
                strokeWidth={2} dot={false}
                activeDot={{ r: 4, fill: '#818cf8' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Top-N Charts */}
      <div className="charts-row">
        <TopNChart title="Top Source IPs" data={summary?.top_ips || []} />
        <TopNChart title="Top Users" data={summary?.top_users || []} />
        <TopNChart title="Top Event Types" data={summary?.top_event_types || []} />
      </div>
    </div>
  );
}

function TopNChart({ title, data }) {
  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">{title}</div>
      </div>
      {data.length === 0 ? (
        <div className="empty-state" style={{ padding: 24 }}>
          <div className="empty-text">No data</div>
        </div>
      ) : (
        <div style={{ height: 250 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" horizontal={false} />
              <XAxis type="number" stroke="#64748b" fontSize={11} />
              <YAxis
                type="category" dataKey="label" width={100}
                stroke="#64748b" fontSize={11}
                tick={{ fill: '#94a3b8' }}
              />
              <Tooltip
                contentStyle={{
                  background: '#111827', border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: 10, fontSize: 12,
                }}
              />
              <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                {data.map((_, idx) => (
                  <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
