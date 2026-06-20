import { useEffect } from 'react';

export default function StatsPanel({ stats, onRefresh }) {
  useEffect(() => {
    onRefresh();
  }, []);

  if (!stats) {
    return (
      <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)' }}>
        <h3>Statistics</h3>
        <div style={{ fontSize: '12px', color: 'var(--text-dim)', marginTop: '8px' }}>Loading...</div>
      </div>
    );
  }

  const rows = [
    ['Total Records', stats.total_records],
    ['Resolved Entities', stats.total_entities],
    ['Records Resolved', stats.resolved_records],
    ['Unresolved', stats.unresolved_records],
    ['Match Edges', stats.total_matches],
    ['Resolution Rate', `${stats.resolution_rate}%`],
  ];

  return (
    <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
        <h3>Statistics</h3>
        <button
          onClick={onRefresh}
          style={{
            padding: '2px 8px',
            background: 'var(--bg-panel)',
            border: '1px solid var(--border-light)',
            borderRadius: '4px',
            color: 'var(--text-muted)',
            fontSize: '11px',
          }}
        >
          Refresh
        </button>
      </div>
      <table style={{ width: '100%', fontSize: '12px' }}>
        <tbody>
          {rows.map(([label, value]) => (
            <tr key={label}>
              <td style={{ color: 'var(--text-dim)', padding: '3px 8px 3px 0' }}>{label}</td>
              <td style={{ color: 'var(--text-primary)', padding: '3px 0', fontWeight: 'bold', textAlign: 'right' }}>
                {value}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
