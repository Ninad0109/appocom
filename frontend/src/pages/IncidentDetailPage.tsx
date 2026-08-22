import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Shield, AlertTriangle, Eye, FileWarning, Clock, BookOpen } from 'lucide-react';
import { fetchIncident, updateIncident, explainViolation } from '../lib/api';
import { useState } from 'react';

const PILLAR_LABELS: Record<string, { label: string; icon: any; color: string }> = {
  PII_LEAKAGE: { label: 'PII Leakage Detection', icon: Eye, color: 'text-red-400' },
  PURPOSE_VIOLATION: { label: 'Purpose Limitation', icon: FileWarning, color: 'text-amber-400' },
  RETENTION_VIOLATION: { label: 'Retention & Erasure', icon: Clock, color: 'text-blue-400' },
};

export const IncidentDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [aiExplanation, setAiExplanation] = useState<any>(null);
  const [aiLoading, setAiLoading] = useState(false);

  const { data: incident, isLoading } = useQuery({
    queryKey: ['incident', id],
    queryFn: () => fetchIncident(id!),
    enabled: !!id,
  });

  const updateStatusMutation = useMutation({
    mutationFn: (newStatus: string) => updateIncident(id!, { status: newStatus }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['incident', id] });
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
    },
  });

  const handleAiExplain = async () => {
    if (!incident) return;
    setAiLoading(true);
    try {
      const piiType = incident.pii_types_detected?.[0] || incident.pillar;
      const data = await explainViolation(piiType);
      setAiExplanation(data);
    } catch {
      setAiExplanation({ explanation: 'Could not fetch AI explanation.', is_ai_generated: false });
    }
    setAiLoading(false);
  };

  if (isLoading) return <div className="p-6 text-white">Loading...</div>;
  if (!incident) return <div className="p-6 text-white">Incident not found</div>;

  const pillarInfo = PILLAR_LABELS[incident.pillar];
  const PillarIcon = pillarInfo?.icon || Shield;

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6 bg-gray-950 min-h-screen text-gray-300">
      <button 
        onClick={() => navigate(-1)}
        className="flex items-center text-sm text-gray-400 hover:text-white transition-colors mb-4"
      >
        <ArrowLeft className="w-4 h-4 mr-1" />
        Back to Incidents
      </button>

      <div className="flex items-center justify-between border-b border-gray-800 pb-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            Incident {incident.id.slice(0, 8)}
            <span className={`px-2.5 py-0.5 rounded text-xs font-medium ${
              incident.status === 'OPEN' ? 'bg-red-900 text-red-300' :
              incident.status === 'INVESTIGATING' ? 'bg-blue-900 text-blue-300' :
              incident.status === 'REMEDIATED' ? 'bg-green-900 text-green-300' :
              'bg-gray-800 text-gray-300'
            }`}>
              {incident.status}
            </span>
            <span className={`px-2.5 py-0.5 rounded text-xs font-medium ${
              incident.severity === 'CRITICAL' ? 'bg-red-900 text-red-300' :
              incident.severity === 'HIGH' ? 'bg-orange-900 text-orange-300' :
              incident.severity === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300' :
              'bg-green-900 text-green-300'
            }`}>
              {incident.severity}
            </span>
          </h1>
          <p className="text-gray-500 text-sm mt-1">{incident.violation_summary}</p>
        </div>
        <div className="flex gap-2">
          {incident.status === 'OPEN' && (
            <button 
              onClick={() => updateStatusMutation.mutate('INVESTIGATING')}
              className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-medium transition-colors"
            >
              Mark Investigating
            </button>
          )}
          {incident.status !== 'REMEDIATED' && incident.status !== 'RESOLVED' && (
            <button 
              onClick={() => updateStatusMutation.mutate('REMEDIATED')}
              className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-medium transition-colors"
            >
              Apply & Mark Remediated
            </button>
          )}
          {incident.status !== 'RESOLVED' && (
            <button 
              onClick={() => updateStatusMutation.mutate('RESOLVED')}
              className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-xs font-medium transition-colors border border-gray-700"
            >
              Mark Resolved
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Overview */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">Overview</h3>
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Source</dt>
              <dd className="text-white">{incident.source_id}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Pillar</dt>
              <dd className="flex items-center gap-1.5">
                <PillarIcon className={`w-3.5 h-3.5 ${pillarInfo?.color || 'text-gray-400'}`} />
                <span className="text-white">{pillarInfo?.label || incident.pillar}</span>
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Rule Code</dt>
              <dd className="text-white font-mono text-xs bg-gray-800 px-2 py-0.5 rounded">
                {incident.rule_code || `DPDP-${incident.pillar.replace('_', '-')}`}
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Event ID</dt>
              <dd className="text-white font-mono text-xs">{incident.event_id?.slice(0, 12)}…</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Detected At</dt>
              <dd className="text-white">{new Date(incident.created_at).toLocaleString()}</dd>
            </div>
          </dl>
        </div>

        {/* Detected PII */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">Detected PII</h3>
          <div className="flex flex-wrap gap-2">
            {(incident.pii_types_detected || []).length > 0 ? (
              (incident.pii_types_detected || []).map((pii: string, i: number) => (
                <span key={i} className="px-3 py-1.5 bg-red-900/30 text-red-300 border border-red-800/40 rounded-lg text-xs font-medium">
                  {pii.replace('IN_', '')}
                </span>
              ))
            ) : (
              <span className="text-gray-500 text-sm">None detected</span>
            )}
          </div>
          {incident.redacted_snippet && (
            <div className="mt-4">
              <p className="text-gray-500 text-xs mb-1">Redacted Snippet</p>
              <pre className="bg-gray-950 p-3 rounded-lg text-xs text-gray-300 border border-gray-800 overflow-x-auto">
                {typeof incident.redacted_snippet === 'string' ? incident.redacted_snippet : JSON.stringify(incident.redacted_snippet, null, 2)}
              </pre>
            </div>
          )}
        </div>

        {/* DPDP Reference */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">DPDP Reference</h3>
          {incident.remediation_advice ? (
            <dl className="space-y-3 text-sm">
              <div>
                <dt className="text-gray-500 text-xs">Section</dt>
                <dd className="text-white font-mono">{incident.remediation_advice.dpdp_section}</dd>
              </div>
              <div>
                <dt className="text-gray-500 text-xs">Risk Level</dt>
                <dd className={`font-medium ${incident.remediation_advice.risk === 'Critical' ? 'text-red-400' : incident.remediation_advice.risk === 'High' ? 'text-orange-400' : 'text-yellow-400'}`}>
                  {incident.remediation_advice.risk}
                </dd>
              </div>
              <div>
                <dt className="text-gray-500 text-xs">Penalty</dt>
                <dd className="text-red-400 font-medium">{incident.remediation_advice.penalty}</dd>
              </div>
              <div>
                <dt className="text-gray-500 text-xs">Title</dt>
                <dd className="text-white">{incident.remediation_advice.title}</dd>
              </div>
            </dl>
          ) : (
            <span className="text-gray-500 text-sm">No reference data</span>
          )}
        </div>
      </div>

      {/* Remediation Steps */}
      {incident.remediation_advice?.steps && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium border-b border-gray-800 pb-2 mb-4">Remediation Steps</h3>
          <ol className="space-y-2">
            {incident.remediation_advice.steps.map((step: string, i: number) => (
              <li key={i} className="flex items-start gap-3 text-sm">
                <span className="bg-blue-500/20 text-blue-400 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0">{i + 1}</span>
                <span className="text-gray-300">{step}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Code Fix */}
      {incident.remediation_advice?.code_fix && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium border-b border-gray-800 pb-2 mb-4">Code Fix</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="text-red-400 text-xs font-medium mb-2">❌ Before</h4>
              <pre className="bg-gray-950 p-3 rounded-lg overflow-x-auto text-xs text-red-400 border border-red-900/30">
                <code>{incident.remediation_advice.code_fix.before}</code>
              </pre>
            </div>
            <div>
              <h4 className="text-emerald-400 text-xs font-medium mb-2">✅ After</h4>
              <pre className="bg-gray-950 p-3 rounded-lg overflow-x-auto text-xs text-emerald-400 border border-emerald-900/30">
                <code>{incident.remediation_advice.code_fix.after}</code>
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* AI Explanation */}
      <div className="bg-gradient-to-r from-purple-900/20 via-gray-900 to-gray-900 border border-purple-800/30 rounded-xl p-6">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-white font-medium flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-purple-400" />
            AI Analysis
          </h3>
          {!aiExplanation && (
            <button onClick={handleAiExplain} disabled={aiLoading} className="px-4 py-1.5 bg-purple-600 hover:bg-purple-500 disabled:bg-gray-700 text-white rounded-lg text-xs font-medium transition-colors">
              {aiLoading ? 'Analyzing...' : 'Get AI Explanation'}
            </button>
          )}
        </div>
        {aiExplanation ? (
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              {aiExplanation.is_ai_generated ? (
                <span className="text-xs bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full">AI Generated</span>
              ) : (
                <span className="text-xs bg-gray-700 text-gray-400 px-2 py-0.5 rounded-full">Deterministic</span>
              )}
              {aiExplanation.severity_assessment && (
                <span className="text-xs bg-red-500/20 text-red-400 px-2 py-0.5 rounded-full">Risk: {aiExplanation.risk_score}/10</span>
              )}
            </div>
            <p className="text-gray-300 text-sm whitespace-pre-wrap">{aiExplanation.explanation}</p>
            {aiExplanation.dpdp_references?.length > 0 && (
              <div className="border-t border-gray-800 pt-3">
                <p className="text-xs text-gray-500 mb-2">DPDP References:</p>
                {aiExplanation.dpdp_references.map((ref: any, i: number) => (
                  <div key={i} className="text-xs text-gray-400 font-mono mb-1">
                    {ref.section} — {ref.title}
                  </div>
                ))}
              </div>
            )}
            {aiExplanation.remediation_steps?.length > 0 && (
              <div className="border-t border-gray-800 pt-3">
                <p className="text-xs text-gray-500 mb-2">AI Remediation:</p>
                <ul className="space-y-1">
                  {aiExplanation.remediation_steps.map((step: string, i: number) => (
                    <li key={i} className="text-xs text-gray-400 flex items-start gap-2">
                      <span className="text-purple-400">•</span> {step}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="text-gray-500 text-sm">Click "Get AI Explanation" for a detailed DPDP analysis of this incident.</p>
        )}
      </div>
    </div>
  );
};
