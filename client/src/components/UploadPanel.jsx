import { useState, useRef } from 'react';
import api from '../api';

export default function UploadPanel({ onIngestComplete }) {
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [step, setStep] = useState('idle'); // 'idle' | 'mapping'
  const [previewData, setPreviewData] = useState(null);
  const [mapping, setMapping] = useState({});
  const fileRef = useRef();

  const handlePreview = async () => {
    const file = fileRef.current?.files[0];
    if (!file) return;

    setUploading(true);
    setResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const resp = await api.post('/ingest/preview', formData);
      const data = resp.data;
      setPreviewData(data);

      // Auto-match columns by case-insensitive name
      const autoMapping = {};
      data.target_fields.forEach((tf) => {
        const match = data.columns.find(
          (c) => c.toLowerCase() === tf.toLowerCase()
        );
        autoMapping[tf] = match || '';
      });
      setMapping(autoMapping);
      setStep('mapping');
    } catch (err) {
      setResult({ error: err.response?.data?.error || err.message });
    }
    setUploading(false);
  };

  const handleIngest = async () => {
    setUploading(true);
    setResult(null);
    try {
      const resp = await api.post('/ingest/mapped', {
        records: previewData.records,
        mapping: mapping,
      });
      setResult(resp.data);
      setStep('idle');
      setPreviewData(null);
      onIngestComplete();
    } catch (err) {
      setResult({ error: err.response?.data?.error || err.message });
    }
    setUploading(false);
  };

  const handleCancel = () => {
    setStep('idle');
    setPreviewData(null);
    setMapping({});
    setResult(null);
  };

  const handleLoadSample = async () => {
    setUploading(true);
    setResult(null);
    try {
      const resp = await api.post('/ingest/sample');
      setResult(resp.data);
      onIngestComplete();
    } catch (err) {
      setResult({ error: err.response?.data?.error || err.message });
    }
    setUploading(false);
  };

  const handleClear = async () => {
    try {
      await api.post('/ingest/clear');
      setResult({ status: 'Database cleared' });
      onIngestComplete();
    } catch (err) {
      setResult({ error: err.message });
    }
  };

  const selectStyle = {
    width: '100%',
    padding: '3px 4px',
    fontSize: '11px',
    background: 'var(--bg-input)',
    color: 'var(--text-primary)',
    border: '1px solid var(--border-light)',
    borderRadius: '3px',
  };

  return (
    <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)' }}>
      <h3>Data Upload</h3>

      {step === 'idle' && (
        <>
          <input
            ref={fileRef}
            type="file"
            accept=".csv,.json,.xlsx"
            style={{
              display: 'block',
              margin: '8px 0',
              fontSize: '12px',
              color: 'var(--text-muted)',
            }}
          />
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={handlePreview}
              disabled={uploading}
              style={{
                flex: 1,
                padding: '8px',
                background: '#8B5E3C',
                border: 'none',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '13px',
                cursor: 'pointer',
              }}
            >
              {uploading ? 'Reading...' : 'Upload & Map Columns'}
            </button>
            <button
              onClick={handleClear}
              style={{
                padding: '8px 12px',
                background: '#BF4F3A',
                border: 'none',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '13px',
                cursor: 'pointer',
              }}
            >
              Clear DB
            </button>
          </div>
          <button
            onClick={handleLoadSample}
            disabled={uploading}
            style={{
              width: '100%',
              marginTop: '8px',
              padding: '6px 8px',
              background: 'var(--bg-panel)',
              border: '1px dashed var(--border-hover)',
              borderRadius: '4px',
              color: 'var(--text-muted)',
              fontSize: '12px',
              cursor: 'pointer',
            }}
          >
            Load Sample Data (10 records, 6 sources)
          </button>
        </>
      )}

      {step === 'mapping' && previewData && (
        <div style={{ marginTop: '8px' }}>
          <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>
            <strong>{previewData.total_rows}</strong> rows detected. Map your columns:
          </div>

          {/* Mapping dropdowns */}
          <table style={{ width: '100%', fontSize: '11px', borderCollapse: 'collapse' }}>
            <thead>
              <tr>
                <th style={{ textAlign: 'left', padding: '4px 4px 4px 0', color: 'var(--text-muted)', borderBottom: '1px solid var(--border-color)' }}>
                  Target Field
                </th>
                <th style={{ textAlign: 'left', padding: '4px 0', color: 'var(--text-muted)', borderBottom: '1px solid var(--border-color)' }}>
                  Source Column
                </th>
              </tr>
            </thead>
            <tbody>
              {previewData.target_fields.map((field) => (
                <tr key={field}>
                  <td style={{ padding: '3px 4px 3px 0', color: 'var(--text-primary)', fontFamily: 'monospace' }}>
                    {field}
                  </td>
                  <td style={{ padding: '3px 0' }}>
                    <select
                      value={mapping[field] || ''}
                      onChange={(e) =>
                        setMapping((prev) => ({ ...prev, [field]: e.target.value }))
                      }
                      style={{
                        ...selectStyle,
                        color: mapping[field] ? 'var(--text-primary)' : 'var(--text-dim)',
                      }}
                    >
                      <option value="">-- skip --</option>
                      {previewData.columns.map((col) => (
                        <option key={col} value={col}>
                          {col}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* Preview table */}
          {previewData.target_fields.some((f) => mapping[f]) && (
            <>
              <div style={{ marginTop: '10px', fontSize: '11px', color: 'var(--text-dim)' }}>
                Preview (first {previewData.preview.length} rows as mapped):
              </div>
              <div style={{ overflowX: 'auto', marginTop: '4px' }}>
                <table style={{ fontSize: '10px', borderCollapse: 'collapse', whiteSpace: 'nowrap' }}>
                  <thead>
                    <tr>
                      {previewData.target_fields
                        .filter((f) => mapping[f])
                        .map((f) => (
                          <th
                            key={f}
                            style={{
                              padding: '3px 6px',
                              borderBottom: '1px solid var(--border-color)',
                              color: 'var(--text-muted)',
                              textAlign: 'left',
                            }}
                          >
                            {f}
                          </th>
                        ))}
                    </tr>
                  </thead>
                  <tbody>
                    {previewData.preview.map((row, i) => (
                      <tr key={i}>
                        {previewData.target_fields
                          .filter((f) => mapping[f])
                          .map((f) => (
                            <td
                              key={f}
                              style={{
                                padding: '2px 6px',
                                color: 'var(--text-primary)',
                                borderBottom: '1px solid var(--border-color)',
                              }}
                            >
                              {row[mapping[f]] || ''}
                            </td>
                          ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          {/* Action buttons */}
          <div style={{ display: 'flex', gap: '8px', marginTop: '10px' }}>
            <button
              onClick={handleCancel}
              style={{
                padding: '6px 12px',
                background: 'var(--bg-panel)',
                border: '1px solid var(--border-light)',
                borderRadius: '4px',
                color: 'var(--text-muted)',
                fontSize: '12px',
                cursor: 'pointer',
              }}
            >
              Cancel
            </button>
            <button
              onClick={handleIngest}
              disabled={uploading}
              style={{
                flex: 1,
                padding: '6px 12px',
                background: '#8B5E3C',
                border: 'none',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '12px',
                cursor: 'pointer',
              }}
            >
              {uploading ? 'Ingesting...' : `Ingest ${previewData.total_rows} Records`}
            </button>
          </div>
        </div>
      )}

      {result && (
        <pre
          style={{
            fontSize: '11px',
            marginTop: '8px',
            color: result.error ? '#BF4F3A' : 'var(--text-dim)',
            background: 'var(--bg-panel)',
            padding: '8px',
            borderRadius: '4px',
            overflowX: 'auto',
          }}
        >
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </div>
  );
}
