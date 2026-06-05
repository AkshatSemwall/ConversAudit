import React, { useState, useRef, useMemo } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis
} from 'recharts';
import { 
  Upload, Activity, MessageSquare, AlertTriangle, 
  CheckCircle, ChevronDown, ChevronUp, BarChart3,
  TrendingUp, FileJson, Layers
} from 'lucide-react';

const COLORS = ['#10b981', '#6366f1', '#f59e0b', '#ef4444'];

const RatingBadge = ({ rating }) => {
  const cls = rating === 'Excellent' ? 'badge-excellent' :
              rating === 'Good' ? 'badge-good' :
              rating === 'Needs Improvement' ? 'badge-needs-improvement' : 'badge-poor';
  return <span className={`badge ${cls}`}>{rating}</span>;
};

function App() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [expandedConv, setExpandedConv] = useState(null);
  const fileInputRef = useRef(null);

  const handleFileUpload = (event) => {
    const file = event.target.files[0];
    if (!file) return;

    setLoading(true);
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const json = JSON.parse(e.target.result);
        setTimeout(() => {
          setData(json);
          setLoading(false);
        }, 600); // slight delay for smooth loading animation
      } catch (err) {
        console.error("Invalid JSON file");
        setLoading(false);
      }
    };
    reader.readAsText(file);
  };

  // Derived Analytics
  const analytics = useMemo(() => {
    if (!data) return null;

    const scores = data.scores || [];
    const totalConvs = scores.length;
    const avgScore = totalConvs ? (scores.reduce((sum, s) => sum + s.overall_score, 0) / totalConvs).toFixed(2) : 0;
    
    // Rating distribution
    const ratings = { 'Excellent': 0, 'Good': 0, 'Needs Improvement': 0, 'Poor': 0 };
    scores.forEach(s => {
      if (ratings[s.overall_rating] !== undefined) {
        ratings[s.overall_rating]++;
      }
    });

    const pieData = Object.keys(ratings).map(key => ({ name: key, value: ratings[key] }));

    // Averages per metric for Radar Chart
    const metricsAcc = {};
    scores.forEach(s => {
      Object.keys(s.metric_scores || {}).forEach(m => {
        if (!metricsAcc[m]) metricsAcc[m] = 0;
        metricsAcc[m] += s.metric_scores[m];
      });
    });
    const radarData = Object.keys(metricsAcc).map(key => ({
      metric: key.replace(/_/g, ' ').toUpperCase(),
      score: Number((metricsAcc[key] / totalConvs).toFixed(2))
    }));

    return {
      totalConvs,
      avgScore,
      pieData,
      radarData,
      failures: data.failure_points || [],
      clusters: data.keyword_clusters || {}
    };
  }, [data]);


  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="custom-tooltip">
          <p className="custom-tooltip-label">{label || payload[0].name}</p>
          <p style={{ color: payload[0].color || '#a5b4fc', fontWeight: 'bold' }}>
            {payload[0].value} {payload[0].name === 'failure_rate_pct' ? '%' : ''}
          </p>
        </div>
      );
    }
    return null;
  };

  if (!data) {
    return (
      <div className="app-container upload-container">
        <div className="glass-panel upload-card" onClick={() => fileInputRef.current.click()}>
          <div className="upload-icon">
            {loading ? <div className="spinner"></div> : <FileJson size={40} />}
          </div>
          {loading ? (
            <>
              <h2>Analyzing Audit Data...</h2>
              <p className="dashboard-subtitle">Processing NLP and Coaching notes</p>
            </>
          ) : (
            <>
              <h2>Upload Audit Summary JSON</h2>
              <p className="dashboard-subtitle">Drop your conversaudit audit_summary.json here to view analytics</p>
              <button className="upload-button">Select File</button>
            </>
          )}
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileUpload} 
            accept=".json" 
            className="hidden-input" 
          />
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
      <header className="dashboard-header">
        <div className="logo-container">
          <div className="logo-icon">
            <Activity size={28} />
          </div>
          <div>
            <h1 className="dashboard-title">ConversAudit</h1>
            <p className="dashboard-subtitle">Sales Conversation Analytics Dashboard</p>
          </div>
        </div>
        <button 
          className="upload-button" 
          style={{ padding: '0.6rem 1.5rem', fontSize: '0.9rem', marginTop: 0 }}
          onClick={() => setData(null)}
        >
          Upload New File
        </button>
      </header>

      <div className="dashboard-grid">
        {/* KPI Cards */}
        <div className="glass-panel stat-card">
          <MessageSquare className="stat-icon" size={48} />
          <div className="stat-value">{analytics.totalConvs}</div>
          <div className="stat-label">Total Conversations</div>
        </div>
        
        <div className="glass-panel stat-card">
          <TrendingUp className="stat-icon" size={48} />
          <div className="stat-value">{analytics.avgScore}</div>
          <div className="stat-label">Average Team Score</div>
        </div>

        <div className="glass-panel stat-card">
          <CheckCircle className="stat-icon" size={48} />
          <div className="stat-value" style={{color: 'var(--success)'}}>
            {analytics.pieData.find(d => d.name === 'Excellent')?.value || 0}
          </div>
          <div className="stat-label">Excellent Calls</div>
        </div>

        <div className="glass-panel stat-card">
          <AlertTriangle className="stat-icon" size={48} />
          <div className="stat-value" style={{color: 'var(--danger)'}}>
            {analytics.pieData.find(d => d.name === 'Poor')?.value || 0}
          </div>
          <div className="stat-label">Critical Failures</div>
        </div>

        {/* Charts */}
        <div className="glass-panel chart-card">
          <div className="chart-header">
            <h3 className="chart-title">Rating Distribution</h3>
            <BarChart3 size={20} color="var(--text-secondary)" />
          </div>
          <div className="chart-wrapper">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={analytics.pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={5}
                  dataKey="value"
                  stroke="none"
                >
                  {analytics.pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <RechartsTooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-panel chart-card">
          <div className="chart-header">
            <h3 className="chart-title">Top Failure Points (%)</h3>
            <AlertTriangle size={20} color="var(--text-secondary)" />
          </div>
          <div className="chart-wrapper">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.failures} layout="vertical" margin={{ top: 0, right: 30, left: 40, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
                <XAxis type="number" stroke="var(--text-secondary)" domain={[0, 100]} />
                <YAxis dataKey="metric" type="category" stroke="var(--text-secondary)" width={120} tickFormatter={(val) => val.replace(/_/g, ' ')} />
                <RechartsTooltip content={<CustomTooltip />} cursor={{fill: 'rgba(255,255,255,0.05)'}} />
                <Bar dataKey="failure_rate_pct" fill="var(--danger)" radius={[0, 4, 4, 0]} barSize={24} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-panel chart-card" style={{ gridColumn: 'span 12' }}>
          <div className="chart-header">
            <h3 className="chart-title">Average Metric Performance</h3>
            <Layers size={20} color="var(--text-secondary)" />
          </div>
          <div className="chart-wrapper" style={{ height: '350px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart cx="50%" cy="50%" outerRadius="80%" data={analytics.radarData}>
                <PolarGrid stroke="var(--border)" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} />
                <PolarRadiusAxis angle={30} domain={[0, 1]} tick={{ fill: 'var(--text-secondary)' }} />
                <Radar name="Score" dataKey="score" stroke="var(--accent-primary)" fill="var(--accent-primary)" fillOpacity={0.4} />
                <RechartsTooltip content={<CustomTooltip />} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Conversation Deep Dive */}
        <div className="glass-panel full-width-card">
          <h3 className="chart-title" style={{ marginBottom: '1.5rem' }}>Detailed Audit Logs</h3>
          
          <div className="conversation-list">
            {data.scores.map((score, idx) => {
              const isExpanded = expandedConv === idx;
              const coachingInfo = data.coaching_notes.find(c => c.conversation_id === score.conversation_id);
              const nlpInfo = data.nlp_analysis.find(n => n.conversation_id === score.conversation_id);
              
              return (
                <div key={idx} className="conversation-item">
                  <div className="conversation-header" onClick={() => setExpandedConv(isExpanded ? null : idx)}>
                    <div className="conversation-info">
                      <span className="conv-id">{score.conversation_id}</span>
                      <RatingBadge rating={score.overall_rating} />
                      <span className="conv-score">Overall Score: <strong>{score.overall_score}</strong></span>
                      {coachingInfo && <span className="conv-score" style={{color: 'var(--text-secondary)'}}>{coachingInfo.summary_feedback}</span>}
                    </div>
                    {isExpanded ? <ChevronUp size={20} color="var(--text-secondary)" /> : <ChevronDown size={20} color="var(--text-secondary)" />}
                  </div>
                  
                  {isExpanded && coachingInfo && (
                    <div className="conversation-details">
                      <div className="detail-section">
                        <h4>Coaching Notes</h4>
                        <ul className="notes-list">
                          {coachingInfo.coaching_notes.map((note, nIdx) => {
                            const isLow = note.includes('| LOW');
                            const isHigh = note.includes('| HIGH');
                            const isAI = note.includes('[AI COACH]');
                            let clsName = 'note-item';
                            if (isAI) clsName += ' ai-note';
                            else if (isLow) clsName += ' low';
                            else if (isHigh) clsName += ' high';
                            else clsName += ' medium';
                            
                            return (
                              <li key={nIdx} className={clsName}>
                                {note.replace('[AI COACH]', '✨ AI Insight:')}
                              </li>
                            );
                          })}
                        </ul>
                      </div>
                      <div className="detail-section">
                        <h4>NLP Sentiment & Insights</h4>
                        {nlpInfo ? (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                            <div className="note-item">
                              <strong>Agent Sentiment:</strong> {nlpInfo.agent_sentiment_label.toUpperCase()} 
                              <span style={{ color: 'var(--text-secondary)', marginLeft: '0.5rem' }}>({nlpInfo.agent_sentiment.compound})</span>
                            </div>
                            <div className="note-item">
                              <strong>Customer Sentiment:</strong> {nlpInfo.customer_sentiment_label.toUpperCase()}
                              <span style={{ color: 'var(--text-secondary)', marginLeft: '0.5rem' }}>({nlpInfo.customer_sentiment.compound})</span>
                            </div>
                            <div>
                              <strong style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', display: 'block', marginBottom: '0.5rem' }}>Top Keywords:</strong>
                              <div className="clusters-container">
                                {nlpInfo.top_agent_keywords.slice(0, 5).map((kw, i) => (
                                  <span key={i} className="cluster-pill">{kw[0]} ({kw[1]})</span>
                                ))}
                              </div>
                            </div>
                          </div>
                        ) : (
                          <p style={{ color: 'var(--text-secondary)' }}>No NLP insights available.</p>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>

      </div>
    </div>
  );
}

export default App;
