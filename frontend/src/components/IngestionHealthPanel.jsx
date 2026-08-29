import { useState, useEffect } from 'react';
import client from '../api/client';

const STATUS_COLORS = {
  green: '#22c55e',
  yellow: '#f59e0b',
  red: '#ef4444',
};

export default function IngestionHealthPanel() {
  const [health, setHealth] = useState(null);
  
  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const res = await client.get('/stats/pipeline-health');
        setHealth(res.data);
      } catch (err) {
        console.error('Failed to fetch pipeline health', err);
      }
    };
    fetchHealth();
    const interval = setInterval(fetchHealth, 5000);
    return () => clearInterval(interval);
  }, []);

  if (!health) return null;

  // Determine node statuses
  // Vector
  let vectorStatus = 'green';
  if (health.vector?.errors > 0) vectorStatus = 'yellow';
  
  // FastAPI
  let fastApiStatus = 'green';
  if (health.fastapi?.normalization_failures > 0) fastApiStatus = 'yellow';
  
  // Postgres
  let pgStatus = 'green';
  if (health.postgres?.active_connections === undefined || health.postgres?.active_connections === null) pgStatus = 'red';

  const formatBytes = (bytes) => {
    if (!bytes) return '0 B';
    const k = 1024, sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="card" style={{ marginBottom: 'var(--spacing-lg)' }}>
      <div className="card-header">
        <div className="card-title">Pipeline Health (Live)</div>
      </div>
      
      <div style={{ display: 'flex', alignItems: 'stretch', justifyContent: 'space-between', padding: '8px 0', gap: '16px' }}>
        
        {/* Vector Node */}
        <div style={{ flex: 1, padding: 16, background: 'rgba(255,255,255,0.03)', borderRadius: 8, border: `1px solid ${STATUS_COLORS[vectorStatus]}40`, position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <div style={{ width: 10, height: 10, borderRadius: '50%', background: STATUS_COLORS[vectorStatus], boxShadow: `0 0 8px ${STATUS_COLORS[vectorStatus]}` }} />
            <h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>Vector Buffer</h3>
          </div>
          <div style={{ fontSize: 13, color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Events In:</span> <span><strong style={{color:'#fff'}}>{(health.vector?.events_in || 0).toLocaleString()}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Events Out:</span> <span><strong style={{color:'#fff'}}>{(health.vector?.events_out || 0).toLocaleString()}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Errors / Retries:</span> <span><strong style={{color: health.vector?.errors > 0 ? '#ef4444' : '#fff'}}>{(health.vector?.errors || 0).toLocaleString()}</strong></span>
            </div>
          </div>
        </div>

        {/* Arrow */}
        <div style={{ display: 'flex', alignItems: 'center', color: '#64748b', fontSize: 20 }}>➔</div>

        {/* FastAPI Node */}
        <div style={{ flex: 1, padding: 16, background: 'rgba(255,255,255,0.03)', borderRadius: 8, border: `1px solid ${STATUS_COLORS[fastApiStatus]}40`, position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <div style={{ width: 10, height: 10, borderRadius: '50%', background: STATUS_COLORS[fastApiStatus], boxShadow: `0 0 8px ${STATUS_COLORS[fastApiStatus]}` }} />
            <h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>FastAPI Ingest</h3>
          </div>
          <div style={{ fontSize: 13, color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Events Processed:</span> <span><strong style={{color:'#fff'}}>{(health.fastapi?.events_processed || 0).toLocaleString()}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Duplicates Skipped:</span> <span><strong style={{color: '#f59e0b'}}>{(health.fastapi?.duplicates_skipped || 0).toLocaleString()}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Insert Latency:</span> <span><strong style={{color:'#fff'}}>{health.fastapi?.latency_ms || 0} ms</strong></span>
            </div>
          </div>
        </div>

        {/* Arrow */}
        <div style={{ display: 'flex', alignItems: 'center', color: '#64748b', fontSize: 20 }}>➔</div>

        {/* PostgreSQL Node */}
        <div style={{ flex: 1, padding: 16, background: 'rgba(255,255,255,0.03)', borderRadius: 8, border: `1px solid ${STATUS_COLORS[pgStatus]}40`, position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <div style={{ width: 10, height: 10, borderRadius: '50%', background: STATUS_COLORS[pgStatus], boxShadow: `0 0 8px ${STATUS_COLORS[pgStatus]}` }} />
            <h3 style={{ margin: 0, fontSize: 16, fontWeight: 600 }}>PostgreSQL</h3>
          </div>
          <div style={{ fontSize: 13, color: '#94a3b8', display: 'flex', flexDirection: 'column', gap: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Active Conns:</span> <span><strong style={{color:'#fff'}}>{health.postgres?.active_connections || 0}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Total DB Size:</span> <span><strong style={{color:'#fff'}}>{formatBytes(health.postgres?.database_size_bytes)}</strong></span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Rows Inserted:</span> <span><strong style={{color:'#fff'}}>{(health.fastapi?.events_inserted || 0).toLocaleString()}</strong></span>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}
