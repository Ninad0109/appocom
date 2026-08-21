import { useState } from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip } from 'recharts';
import { Shield, ShieldAlert, ShieldCheck, Eye, FileWarning, Clock, Activity, Zap, Lock, Brain, ChevronRight, AlertTriangle, CheckCircle } from 'lucide-react';
import { useRealtimeCompliance } from '../hooks/useRealtimeCompliance';

const COLORS = ['#ef4444', '#f59e0b', '#3b82f6', '#10b981', '#8b5cf6', '#ec4899'];

const PILLAR_INFO: Record<string, { label: string; icon: any; color: string; description: string; section: string }> = {
  PII_LEAKAGE: {
    label: 'PII Leakage Detection',
    icon: Eye,
    color: 'text-red-400',
    description: 'Unmasked sensitive data in logs/API responses',
    section: 'DPDP Sec 8(5) — Security Safeguards',
  },
  PURPOSE_VIOLATION: {
    label: 'Purpose Limitation',
    icon: FileWarning,
    color: 'text-amber-400',
    description: 'Data collected beyond declared consent scope',
    section: 'DPDP Sec 6(1) — Purpose Limitation',
  },
  RETENTION_VIOLATION: {
    label: 'Retention & Erasure',
    icon: Clock,
    color: 'text-blue-400',
    description: 'Data retained beyond permitted duration',
    section: 'DPDP Sec 8(7) — Retention Limits',
  },
};

const PII_LABELS: Record<string, string> = {
  IN_AADHAAR: 'Aadhaar',
  IN_PAN: 'PAN Card',
  IN_PHONE_NUMBER: 'Phone Number',
  EMAIL_ADDRESS: 'Email',
  PERSON: 'Person Name',
  CREDIT_CARD: 'Credit Card',
  IN_VOTER_ID: 'Voter ID',
  IN_PASSPORT: 'Passport',
};

export const DashboardPage = () => {
  const { stats, incidents, isConnected, isLoading } = useRealtimeCompliance();
  const [aiQuery, setAiQuery] = useState('');
  const [aiResponse, setAiResponse] = useState<any>(null);
  const [aiLoading, setAiLoading] = useState(false);

  const handleAiChat = async () => {
    if (!aiQuery.trim()) return;
    setAiLoading(true);
    try {
      const res = await fetch('/api/v1/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: aiQuery }),
      });
      const data = await res.json();
      setAiResponse(data);
    } catch {
      setAiResponse({ answer: 'Error connecting to AI agent.', is_ai_generated: false });
    }
    setAiLoading(false);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4" />
          <p className="text-gray-400">Loading compliance data...</p>
        </div>
      </div>
    );
  }

  const score = stats?.compliance_score ?? 100;
  const scoreColor = score >= 90 ? 'text-emerald-400' : score >= 70 ? 'text-amber-400' : 'text-red-400';
  const scoreBg = score >= 90 ? 'from-emerald-500/20' : score >= 70 ? 'from-amber-500/20' : 'from-red-500/20';
  const scoreRing = score >= 90 ? 'stroke-emerald-500' : score >= 70 ? 'stroke-amber-500' : 'stroke-red-500';

  const piiData = stats?.pii_type_breakdown
    ? Object.entries(stats.pii_type_breakdown).map(([name, value]) => ({
        name: PII_LABELS[name] || name,
        value: value as number,
        fullName: name,
      }))
    : [];

  const pillarData = stats?.pillar_breakdown
    ? Object.entries(stats.pillar_breakdown).map(([name, value]) => ({
        name: PILLAR_INFO[name]?.label || name,
        value: value as number,
        fullName: name,
      }))
    : [];

  const recentIncidents = incidents?.items?.slice(0, 8) || [];

  // SVG circle for compliance gauge
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (score / 100) * circumference;

  return (
    <div className="p-6 space-y-6 bg-gray-950 min-h-screen">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-blue-900/40 via-purple-900/30 to-gray-900 border border-blue-800/30 rounded-2xl p-6 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="bg-blue-500/20 p-3 rounded-xl">
            <Shield className="w-8 h-8 text-blue-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">DPDPA Privacy Sentinel</h1>
            <p className="text-gray-400 text-sm mt-1">Real-Time Compliance Monitoring • Digital Personal Data Protection Act, 2023</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${isConnected ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-red-500/20 text-red-400 border border-red-500/30'}`}>
            <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
            {isConnected ? 'Live Monitoring' : 'Offline'}
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full text-xs bg-gray-800 text-gray-400 border border-gray-700">
            <Lock className="w-3 h-3" />
            AES-256-GCM • HMAC-SHA256
          </div>
        </div>
      </div>

      {/* Main KPI Row */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        {/* Compliance Score Gauge */}
        <div className={`bg-gradient-to-b ${scoreBg} to-gray-900 border border-gray-800 rounded-2xl p-6 flex flex-col items-center justify-center`}>
          <div className="relative w-32 h-32">
            <svg className="w-full h-full -rotate-90" viewBox="0 0 120 120">
              <circle cx="60" cy="60" r={radius} fill="none" stroke="#1f2937" strokeWidth="8" />
              <circle cx="60" cy="60" r={radius} fill="none" className={scoreRing} strokeWidth="8" strokeDasharray={circumference} strokeDashoffset={dashOffset} strokeLinecap="round" style={{ transition: 'stroke-dashoffset 1s ease' }} />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className={`text-3xl font-bold ${scoreColor}`}>{score.toFixed(0)}%</span>
            </div>
          </div>
          <p className="text-gray-400 text-xs mt-2 font-medium">COMPLIANCE SCORE</p>
        </div>

        {/* Total Events */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-blue-500/20 p-2 rounded-lg"><Activity className="w-5 h-5 text-blue-400" /></div>
            <span className="text-gray-400 text-sm font-medium">Events Processed</span>
          </div>
          <p className="text-3xl font-bold text-white">{stats?.total_events ?? 0}</p>
          <p className="text-xs text-gray-500 mt-1">{stats?.events_today ?? 0} today</p>
        </div>

        {/* Total Violations */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-red-500/20 p-2 rounded-lg"><ShieldAlert className="w-5 h-5 text-red-400" /></div>
            <span className="text-gray-400 text-sm font-medium">Violations</span>
          </div>
          <p className="text-3xl font-bold text-white">{stats?.total_violations ?? 0}</p>
          <p className="text-xs text-red-400 mt-1">{stats?.violations_today ?? 0} today</p>
        </div>

        {/* Open Incidents */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-amber-500/20 p-2 rounded-lg"><AlertTriangle className="w-5 h-5 text-amber-400" /></div>
            <span className="text-gray-400 text-sm font-medium">Open Incidents</span>
          </div>
          <p className="text-3xl font-bold text-white">{stats?.open_incidents ?? 0}</p>
          <p className="text-xs text-gray-500 mt-1">Requiring attention</p>
        </div>

        {/* Critical */}
        <div className="bg-red-950/40 border border-red-900/40 rounded-2xl p-6">
          <div className="flex items-center gap-3 mb-3">
            <div className="bg-red-500/20 p-2 rounded-lg"><Zap className="w-5 h-5 text-red-400" /></div>
            <span className="text-red-400 text-sm font-medium">Critical</span>
          </div>
          <p className="text-3xl font-bold text-red-400">{stats?.critical_incidents ?? 0}</p>
          <p className="text-xs text-red-500/70 mt-1">Immediate action needed</p>
        </div>
      </div>

      {/* Three Pillars Status */}
      <div>
        <h2 className="text-lg font-semibold text-white mb-3 flex items-center gap-2">
          <Shield className="w-5 h-5 text-blue-400" />
          Compliance Pillars
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {Object.entries(PILLAR_INFO).map(([key, info]) => {
            const Icon = info.icon;
            const count = (stats?.pillar_breakdown as any)?.[key] ?? 0;
            const isClean = count === 0;
            return (
              <div key={key} className={`rounded-2xl p-5 border ${isClean ? 'bg-gray-900 border-gray-800' : 'bg-gray-900 border-red-900/40'}`}>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${isClean ? 'bg-emerald-500/10' : 'bg-red-500/10'}`}>
                      <Icon className={`w-5 h-5 ${isClean ? 'text-emerald-400' : info.color}`} />
                    </div>
                    <div>
                      <h3 className="text-white font-medium text-sm">{info.label}</h3>
                      <p className="text-gray-500 text-xs mt-0.5">{info.description}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {isClean ? (
                      <span className="flex items-center gap-1 text-xs bg-emerald-500/10 text-emerald-400 px-2.5 py-1 rounded-full border border-emerald-500/20">
                        <CheckCircle className="w-3 h-3" /> Compliant
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-xs bg-red-500/10 text-red-400 px-2.5 py-1 rounded-full border border-red-500/20">
                        <AlertTriangle className="w-3 h-3" /> {count} Violation{count !== 1 ? 's' : ''}
                      </span>
                    )}
                  </div>
                </div>
                <p className="text-gray-600 text-xs mt-3 font-mono">{info.section}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Charts + Live Feed Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* PII Type Breakdown */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <Eye className="w-4 h-4 text-red-400" />
            PII Types Detected
          </h3>
          {piiData.length > 0 ? (
            <>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={piiData} cx="50%" cy="50%" innerRadius={45} outerRadius={70} paddingAngle={4} dataKey="value">
                      {piiData.map((_entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', borderRadius: '8px' }} itemStyle={{ color: '#fff' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2 mt-2">
                {piiData.map((item, i) => (
                  <div key={item.name} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <span className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                      <span className="text-gray-300">{item.name}</span>
                    </div>
                    <span className="text-white font-medium">{item.value}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex flex-col items-center justify-center h-48 text-gray-500">
              <ShieldCheck className="w-10 h-10 mb-2 text-emerald-500/40" />
              <p className="text-sm">No PII leakage detected</p>
            </div>
          )}
        </div>

        {/* Pillar Bar Chart */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <Shield className="w-4 h-4 text-blue-400" />
            Violations by Pillar
          </h3>
          {pillarData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={pillarData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                  <XAxis type="number" stroke="#6b7280" fontSize={12} />
                  <YAxis dataKey="name" type="category" stroke="#9ca3af" fontSize={11} width={120} tickLine={false} />
                  <RechartsTooltip contentStyle={{ backgroundColor: '#111827', borderColor: '#374151', borderRadius: '8px' }} itemStyle={{ color: '#fff' }} />
                  <Bar dataKey="value" fill="#3b82f6" radius={[0, 6, 6, 0]} barSize={24} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-gray-500">
              <ShieldCheck className="w-10 h-10 mb-2 text-emerald-500/40" />
              <p className="text-sm">All pillars compliant</p>
            </div>
          )}
        </div>

        {/* Live Incident Feed */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-emerald-400" />
            Live Incident Feed
            {isConnected && <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />}
          </h3>
          <div className="space-y-3 max-h-[340px] overflow-y-auto pr-1">
            {recentIncidents.length > 0 ? recentIncidents.map((incident: any) => (
              <div key={incident.id} className="bg-gray-800/60 rounded-xl p-3 flex items-start gap-3 hover:bg-gray-800 transition-colors cursor-pointer group">
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase shrink-0 mt-0.5 ${
                  incident.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                  incident.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                  incident.severity === 'MEDIUM' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30' :
                  'bg-gray-700 text-gray-400 border border-gray-600'
                }`}>
                  {incident.severity}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white truncate">{incident.summary || `${PILLAR_INFO[incident.pillar]?.label || incident.pillar} Violation`}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {incident.source_id || incident.source_service} • {new Date(incident.created_at).toLocaleTimeString()}
                  </p>
                </div>
                <ChevronRight className="w-4 h-4 text-gray-600 group-hover:text-gray-400 shrink-0 mt-1" />
              </div>
            )) : (
              <div className="text-gray-500 text-sm text-center py-8">
                <Activity className="w-8 h-8 mx-auto mb-2 opacity-30" />
                No incidents yet. Send events to see violations.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* AI Compliance Agent */}
      <div className="bg-gradient-to-r from-purple-900/20 via-gray-900 to-gray-900 border border-purple-800/30 rounded-2xl p-6">
        <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
          <Brain className="w-5 h-5 text-purple-400" />
          AI Compliance Agent
          <span className="text-xs bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full border border-purple-500/30">RAG-Powered</span>
        </h3>
        <div className="flex gap-3">
          <input
            type="text"
            value={aiQuery}
            onChange={(e) => setAiQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAiChat()}
            placeholder="Ask about DPDP compliance... e.g. 'What are the penalties for Aadhaar leakage?'"
            className="flex-1 bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-3 text-sm placeholder-gray-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/20"
          />
          <button
            onClick={handleAiChat}
            disabled={aiLoading || !aiQuery.trim()}
            className="bg-purple-600 hover:bg-purple-500 disabled:bg-gray-700 disabled:text-gray-500 text-white px-6 py-3 rounded-xl text-sm font-medium transition-colors"
          >
            {aiLoading ? 'Thinking...' : 'Ask AI'}
          </button>
        </div>
        {aiResponse && (
          <div className="mt-4 bg-gray-800/60 rounded-xl p-4 border border-gray-700">
            <div className="flex items-center gap-2 mb-2">
              {aiResponse.is_ai_generated ? (
                <span className="text-xs bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full">AI Generated</span>
              ) : (
                <span className="text-xs bg-gray-700 text-gray-400 px-2 py-0.5 rounded-full">Deterministic</span>
              )}
            </div>
            <p className="text-gray-300 text-sm whitespace-pre-wrap">{aiResponse.answer || aiResponse.explanation}</p>
            {aiResponse.references && aiResponse.references.length > 0 && (
              <div className="mt-3 border-t border-gray-700 pt-3">
                <p className="text-xs text-gray-500 mb-1">References:</p>
                {aiResponse.references.map((ref: any, i: number) => (
                  <p key={i} className="text-xs text-gray-400 font-mono">{ref.section} — {ref.title}</p>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
