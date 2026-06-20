import { useState } from 'react';
import api from '../api';

export default function ResolutionPanel({ onResolutionComplete }) {
  const [running, setRunning] = useState(false);
  const [threshold, setThreshold] = useState(0.85);
  const [result, setResult] = useState(null);

  const handleExport = () => {
    const link = document.createElement('a');
    link.href = '/api/resolve/export';
    link.download = 'resolved_entities.xlsx';
    link.click();
  };

  const handleResolve = async () => {
    setRunning(true);
    setResult(null);
    try {
      const resp = await api.post('/resolve/run', { name_threshold: threshold });
      setResult(resp.data);
      onResolutionComplete();
    } catch (err) {
      setResult({ error: err.response?.data?.error || err.message });
    }
    setRunning(false);
  };

  return (
    <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)' }}>
      <h3>Resolution</h3>
      <label style={{ fontSize: '12px', display: 'block', margin: '8px 0', color: 'var(--text-muted)' }}>
        Name Match Threshold: <strong style={{ color: 'var(--text-primary)' }}>{threshold}</strong>
        <input
          type="range"
          min="0.5"
          max="1.0"
          step="0.05"
          value={threshold}
          onChange={(e) => setThreshold(parseFloat(e.target.value))}
          style={{ width: '100%', marginTop: '4px' }}
        />
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--text-dim)' }}>
          <span>Loose (0.5)</span>
          <span>Strict (1.0)</span>
        </div>
      </label>
      <button
        onClick={handleResolve}
        disabled={running}
        style={{
          width: '100%',
          padding: '8px',
          background: '#C4883C',
          border: 'none',
          borderRadius: '4px',
          color: '#fff',
          fontSize: '13px',
        }}
      >
        {running ? 'Resolving...' : 'Run Entity Resolution'}
      </button>
      <button
        onClick={handleExport}
        style={{
          width: '100%',
          marginTop: '8px',
          padding: '6px 8px',
          background: 'var(--bg-panel)',
          border: '1px solid var(--border-light)',
          borderRadius: '4px',
          color: 'var(--text-muted)',
          fontSize: '12px',
          cursor: 'pointer',
        }}
      >
        Export Results as Excel
      </button>
      {result && (
        <pre style={{
          fontSize: '11px',
          marginTop: '8px',
          color: result.error ? '#BF4F3A' : 'var(--text-dim)',
          background: 'var(--bg-panel)',
          padding: '8px',
          borderRadius: '4px',
          overflowX: 'auto',
        }}>
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </div>
  );
}
