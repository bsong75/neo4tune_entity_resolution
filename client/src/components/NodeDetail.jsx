import { NODE_COLORS } from '../constants';

const FIELD_CONFIG = {
  RawRecord: ['source_id', 'source_system', 'first_name', 'last_name', 'dob', 'ssn', 'phone', 'email', 'address'],
  ResolvedEntity: ['entity_id', 'member_count'],
  Phone: ['number'],
  Email: ['address'],
  Address: ['value'],
  DOB: ['date'],
  SSN: ['number'],
};

const FIELD_LABELS = {
  source_id: 'Source ID',
  source_system: 'Source',
  first_name: 'First Name',
  last_name: 'Last Name',
  dob: 'DOB',
  ssn: 'SSN',
  phone: 'Phone',
  email: 'Email',
  address: 'Address',
  entity_id: 'Entity ID',
  member_count: 'Members',
  number: 'Number',
  value: 'Value',
  date: 'Date',
};

function getEntries(node) {
  const fields = FIELD_CONFIG[node.label];
  if (!fields) {
    return Object.entries(node.properties || {});
  }
  return fields
    .filter((key) => node.properties?.[key] !== undefined && node.properties[key] !== '')
    .map((key) => [FIELD_LABELS[key] || key, node.properties[key]]);
}

export default function NodeDetail({ node, onClose }) {
  if (!node) return null;

  const entries = getEntries(node);
  const badgeColor = NODE_COLORS[node.label] || node.color || '#999';

  return (
    <div style={{
      position: 'absolute',
      top: '16px',
      right: '16px',
      background: 'var(--bg-panel)',
      border: '1px solid var(--border-hover)',
      borderRadius: '8px',
      padding: '16px',
      minWidth: '250px',
      maxWidth: '350px',
      color: 'var(--text-primary)',
      zIndex: 10,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
        <span style={{
          background: badgeColor,
          padding: '2px 10px',
          borderRadius: '12px',
          fontSize: '12px',
          fontWeight: 'bold',
          color: '#fff',
        }}>
          {node.label}
        </span>
        <button
          onClick={onClose}
          style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '16px' }}
        >
          x
        </button>
      </div>
      <table style={{ width: '100%', fontSize: '12px' }}>
        <tbody>
          {entries.map(([key, value]) => (
            <tr key={key}>
              <td style={{ color: 'var(--text-dim)', padding: '2px 8px 2px 0', verticalAlign: 'top' }}>{key}</td>
              <td style={{ color: 'var(--text-secondary)', padding: '2px 0', wordBreak: 'break-all' }}>
                {String(value)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
