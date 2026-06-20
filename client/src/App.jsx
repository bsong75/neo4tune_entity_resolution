import { useState, useCallback, useEffect, useRef } from 'react';
import useGraphData from './hooks/useGraphData';
import GraphCanvas from './components/GraphCanvas';
import UploadPanel from './components/UploadPanel';
import NodeDetail from './components/NodeDetail';
import StatsPanel from './components/StatsPanel';
import ResolutionPanel from './components/ResolutionPanel';
import api from './api';
import './App.css';

function App() {
  const { graphData, replaceGraphData, mergeGraphData, removeNodes, clearGraphData } = useGraphData();
  const [selectedNode, setSelectedNode] = useState(null);
  const [selectedLink, setSelectedLink] = useState(null);
  const [sidebarWidth, setSidebarWidth] = useState(380);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const isResizing = useRef(false);
  const [loading, setLoading] = useState(false);
  const [theme, setTheme] = useState('dark');
  const [stats, setStats] = useState(null);
  const [entities, setEntities] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const refreshGraph = useCallback(async () => {
    setLoading(true);
    try {
      const resp = await api.get('/graph/full');
      replaceGraphData(resp.data);
    } catch (err) {
      console.error('Failed to load graph:', err);
    }
    setLoading(false);
  }, [replaceGraphData]);

  const refreshStats = useCallback(async () => {
    try {
      const resp = await api.get('/resolve/stats');
      setStats(resp.data);
    } catch (err) {
      console.error('Failed to load stats:', err);
    }
  }, []);

  const refreshEntities = useCallback(async () => {
    try {
      const resp = await api.get('/graph/entities');
      setEntities(resp.data.entities || []);
    } catch (err) {
      console.error('Failed to load entities:', err);
    }
  }, []);

  const handleRefreshAll = useCallback(() => {
    refreshGraph();
    refreshStats();
    refreshEntities();
  }, [refreshGraph, refreshStats, refreshEntities]);

  const handleViewEntity = useCallback(async (entityId) => {
    setLoading(true);
    try {
      const resp = await api.get(`/graph/entity/${entityId}`);
      replaceGraphData(resp.data);
    } catch (err) {
      console.error('Failed to load entity:', err);
    }
    setLoading(false);
  }, [replaceGraphData]);

  const handleSearch = useCallback(async (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    setLoading(true);
    try {
      const resp = await api.get('/graph/search', { params: { q: searchQuery } });
      replaceGraphData(resp.data);
    } catch (err) {
      console.error('Search failed:', err);
    }
    setLoading(false);
  }, [searchQuery, replaceGraphData]);

  const nodeOrder = ['RawRecord', 'ResolvedEntity', 'Phone', 'Email', 'Address', 'DOB', 'SSN'];

  const handleMouseDown = useCallback((e) => {
    e.preventDefault();
    isResizing.current = true;
    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';

    const onMouseMove = (e) => {
      if (!isResizing.current) return;
      const newWidth = Math.max(280, Math.min(600, e.clientX));
      setSidebarWidth(newWidth);
    };
    const onMouseUp = () => {
      isResizing.current = false;
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      document.removeEventListener('mousemove', onMouseMove);
      document.removeEventListener('mouseup', onMouseUp);
    };
    document.addEventListener('mousemove', onMouseMove);
    document.addEventListener('mouseup', onMouseUp);
  }, []);

  return (
    <div className="app-container">
      {!sidebarCollapsed && (
        <div className="sidebar" style={{ width: sidebarWidth }}>
          <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)' }}>
            <h2 style={{ fontSize: '18px', marginBottom: '8px' }}>Entity Resolution</h2>
            <form onSubmit={handleSearch} style={{ display: 'flex', gap: '4px' }}>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by name, phone, SSN..."
                style={{
                  flex: 1,
                  padding: '6px 8px',
                  background: 'var(--bg-input)',
                  border: '1px solid var(--border-light)',
                  borderRadius: '4px',
                  color: 'var(--text-primary)',
                  fontSize: '12px',
                }}
              />
              <button
                type="submit"
                style={{
                  padding: '6px 12px',
                  background: '#8B5E3C',
                  border: 'none',
                  borderRadius: '4px',
                  color: '#fff',
                  fontSize: '12px',
                }}
              >
                Search
              </button>
            </form>
          </div>

          <UploadPanel onIngestComplete={handleRefreshAll} />
          <ResolutionPanel onResolutionComplete={handleRefreshAll} />
          <StatsPanel stats={stats} onRefresh={refreshStats} />

          {/* Resolved Entities List */}
          <div style={{ padding: '16px', borderTop: '1px solid var(--border-color)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <h3>Resolved Entities</h3>
              <button
                onClick={refreshEntities}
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
            {entities.length === 0 && (
              <div style={{ fontSize: '12px', color: 'var(--text-dim)' }}>
                No entities resolved yet
              </div>
            )}
            {entities.map((entity) => (
              <div
                key={entity.entity_id}
                className="entity-item"
                onClick={() => handleViewEntity(entity.entity_id)}
              >
                <div style={{ fontWeight: 'bold', color: '#DAA520', marginBottom: '4px' }}>
                  {entity.entity_id} ({entity.member_count} records)
                </div>
                {entity.members.map((m, i) => (
                  <div key={i} style={{ color: 'var(--text-dim)', fontSize: '11px' }}>
                    {m.first_name} {m.last_name} ({m.source_system})
                  </div>
                ))}
              </div>
            ))}
          </div>

          {/* View Full Graph Button */}
          <div style={{ padding: '16px', borderTop: '1px solid var(--border-color)' }}>
            <button
              onClick={refreshGraph}
              style={{
                width: '100%',
                padding: '8px',
                background: '#6B5344',
                border: 'none',
                borderRadius: '4px',
                color: '#fff',
                fontSize: '13px',
              }}
            >
              View Full Graph
            </button>
          </div>
        </div>
      )}

      {/* Sidebar resize handle */}
      {!sidebarCollapsed && (
        <div
          className="sidebar-resize-handle"
          style={{ left: sidebarWidth - 3 }}
          onMouseDown={handleMouseDown}
        />
      )}

      {/* Sidebar toggle */}
      <button
        onClick={() => setSidebarCollapsed((c) => !c)}
        style={{
          position: 'absolute',
          top: '8px',
          left: sidebarCollapsed ? '8px' : sidebarWidth + 12,
          zIndex: 20,
          background: '#6B5344',
          border: 'none',
          borderRadius: '4px',
          color: '#fff',
          cursor: 'pointer',
          fontSize: '14px',
          padding: '4px 8px',
          transition: 'left 0.15s ease',
        }}
        title={sidebarCollapsed ? 'Show sidebar' : 'Hide sidebar'}
      >
        {sidebarCollapsed ? '\u25B6' : '\u25C0'}
      </button>

      {/* Theme toggle */}
      <button
        onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
        style={{
          position: 'absolute',
          top: '8px',
          left: sidebarCollapsed ? '40px' : sidebarWidth + 44,
          zIndex: 20,
          background: '#6B5344',
          border: 'none',
          borderRadius: '4px',
          color: '#fff',
          cursor: 'pointer',
          fontSize: '14px',
          padding: '4px 8px',
          transition: 'left 0.15s ease',
        }}
        title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      >
        {theme === 'dark' ? '\u2600' : '\u263E'}
      </button>

      <div className="graph-area">
        <GraphCanvas
          graphData={graphData}
          removeNodes={removeNodes}
          selectedNode={selectedNode}
          onNodeClick={(node) => { setSelectedNode(node); if (node) setSelectedLink(null); }}
          selectedLink={selectedLink}
          onLinkClick={(link) => { setSelectedLink(link); if (link) setSelectedNode(null); }}
          loading={loading}
          theme={theme}
        />
        <NodeDetail node={selectedNode} onClose={() => setSelectedNode(null)} />
        <div className="graph-stats">
          {(() => {
            const counts = {};
            graphData.nodes.forEach((n) => {
              const lbl = n.label || 'Other';
              counts[lbl] = (counts[lbl] || 0) + 1;
            });
            const parts = nodeOrder
              .filter((l) => counts[l])
              .map((l) => `${counts[l]} ${l}`);
            Object.keys(counts).filter((l) => !nodeOrder.includes(l)).forEach((l) => parts.push(`${counts[l]} ${l}`));
            return parts.join(', ') || 'No data loaded';
          })()}
        </div>
      </div>
    </div>
  );
}

export default App;
