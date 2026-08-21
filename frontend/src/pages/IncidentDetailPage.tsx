import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { fetchIncident, updateIncident } from '../lib/api';

export const IncidentDetailPage = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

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

  if (isLoading) return <div className="p-6 text-white">Loading...</div>;
  if (!incident) return <div className="p-6 text-white">Incident not found</div>;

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
        </div>
        <div className="flex gap-2">
          {incident.status === 'OPEN' && (
            <button 
              onClick={() => updateStatusMutation.mutate('INVESTIGATING')}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors"
            >
              Mark Investigating
            </button>
          )}
          {incident.status !== 'RESOLVED' && (
            <button 
              onClick={() => updateStatusMutation.mutate('RESOLVED')}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-sm font-medium transition-colors border border-gray-700"
            >
              Mark Resolved
            </button>
          )}
          {incident.status !== 'RESOLVED' && (
            <button 
              onClick={() => updateStatusMutation.mutate('RESOLVED')} // In a real app this might be a different flow for False Positive
              className="px-4 py-2 bg-transparent hover:bg-gray-800 text-gray-400 hover:text-white rounded-lg text-sm transition-colors border border-gray-700"
            >
              False Positive
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">Overview</h3>
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between">
              <dt className="text-gray-500">Source</dt>
              <dd className="text-white">{incident.source_service}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Pillar</dt>
              <dd className="text-white">{incident.pillar}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Rule Code</dt>
              <dd className="text-white font-mono text-xs bg-gray-800 px-1 rounded">{incident.rule_code}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-gray-500">Detected At</dt>
              <dd className="text-white">{new Date(incident.created_at).toLocaleString()}</dd>
            </div>
          </dl>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">Detected PII</h3>
          <div className="flex flex-wrap gap-2">
            {incident.detected_pii?.length > 0 ? (
              incident.detected_pii.map((pii: string, i: number) => (
                <span key={i} className="px-2.5 py-1 bg-indigo-900/50 text-indigo-300 border border-indigo-800 rounded text-xs font-medium">
                  {pii}
                </span>
              ))
            ) : (
              <span className="text-gray-500 text-sm">None detected</span>
            )}
          </div>
        </div>
      </div>

      {incident.redacted_content && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4 border-b border-gray-800 pb-2">Redacted Content Snippet</h3>
          <pre className="bg-gray-950 p-4 rounded-lg overflow-x-auto text-sm text-gray-300 border border-gray-800">
            <code>
              {typeof incident.redacted_content === 'string' 
                ? incident.redacted_content 
                : JSON.stringify(incident.redacted_content, null, 2)}
            </code>
          </pre>
        </div>
      )}

      {incident.remediation_advice && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 space-y-4">
          <h3 className="text-white font-medium border-b border-gray-800 pb-2">Remediation Advice</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-red-900/10 border border-red-900/30 p-4 rounded-lg">
              <h4 className="text-red-400 text-sm font-medium mb-1">Risk</h4>
              <p className="text-sm text-gray-300">{incident.remediation_advice.risk}</p>
            </div>
            <div className="bg-orange-900/10 border border-orange-900/30 p-4 rounded-lg">
              <h4 className="text-orange-400 text-sm font-medium mb-1">DPDP Section / Penalty</h4>
              <p className="text-sm text-gray-300">{incident.remediation_advice.dpdp_section} - {incident.remediation_advice.penalty}</p>
            </div>
          </div>

          <div>
            <h4 className="text-white text-sm font-medium mb-2">Steps to Resolve</h4>
            <ol className="list-decimal list-inside space-y-1 text-sm text-gray-300">
              {incident.remediation_advice.steps?.map((step: string, i: number) => (
                <li key={i}>{step}</li>
              ))}
            </ol>
          </div>

          {incident.remediation_advice.code_fix && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              <div>
                <h4 className="text-gray-400 text-sm font-medium mb-2">Before</h4>
                <pre className="bg-gray-950 p-3 rounded-lg overflow-x-auto text-xs text-red-400 border border-gray-800">
                  <code>{incident.remediation_advice.code_fix.before}</code>
                </pre>
              </div>
              <div>
                <h4 className="text-gray-400 text-sm font-medium mb-2">After</h4>
                <pre className="bg-gray-950 p-3 rounded-lg overflow-x-auto text-xs text-green-400 border border-gray-800">
                  <code>{incident.remediation_advice.code_fix.after}</code>
                </pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
