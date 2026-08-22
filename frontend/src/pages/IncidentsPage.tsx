import { useState, useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { fetchIncidents } from '../lib/api';
import { useWebSocket } from '../hooks/useWebSocket';

export const IncidentsPage = () => {
  const [searchParams] = useSearchParams();
  const [status, setStatus] = useState<string>('');
  const [severity, setSeverity] = useState<string>('');
  const [pillar, setPillar] = useState<string>(searchParams.get('pillar') || '');
  const [page, setPage] = useState(1);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { lastMessage, isConnected } = useWebSocket();

  const { data, isLoading } = useQuery({
    queryKey: ['incidents', status, severity, pillar, page],
    queryFn: () => fetchIncidents({ status, severity, pillar, page, per_page: 20 }),
  });

  // Re-fetch incidents automatically whenever a live WebSocket violation arrives
  useEffect(() => {
    if (lastMessage && lastMessage.type === 'violation') {
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
    }
  }, [lastMessage, queryClient]);

  return (
    <div className="p-6 bg-gray-950 min-h-screen">
      <div className="mb-6 flex flex-col md:flex-row gap-4">
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-gray-900 border border-gray-800 text-white rounded-lg px-4 py-2"
        >
          <option value="">All Statuses</option>
          <option value="OPEN">Open</option>
          <option value="INVESTIGATING">Investigating</option>
          <option value="REMEDIATED">Remediated</option>
          <option value="RESOLVED">Resolved</option>
        </select>
        
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="bg-gray-900 border border-gray-800 text-white rounded-lg px-4 py-2"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>

        <select
          value={pillar}
          onChange={(e) => setPillar(e.target.value)}
          className="bg-gray-900 border border-gray-800 text-white rounded-lg px-4 py-2"
        >
          <option value="">All Pillars</option>
          <option value="PII_LEAKAGE">PII Leakage</option>
          <option value="PURPOSE_VIOLATION">Purpose Violation</option>
          <option value="RETENTION_VIOLATION">Retention Violation</option>
        </select>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-gray-400">
            <thead className="bg-gray-800/50 text-gray-300">
              <tr>
                <th className="px-6 py-4 font-medium">Severity</th>
                <th className="px-6 py-4 font-medium">Source</th>
                <th className="px-6 py-4 font-medium">Pillar</th>
                <th className="px-6 py-4 font-medium">Summary</th>
                <th className="px-6 py-4 font-medium">PII Types</th>
                <th className="px-6 py-4 font-medium">DPDP Section</th>
                <th className="px-6 py-4 font-medium">Status</th>
                <th className="px-6 py-4 font-medium">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {isLoading ? (
                <tr><td colSpan={8} className="px-6 py-4 text-center">Loading...</td></tr>
              ) : (
                data?.items?.map((incident: any) => (
                  <tr 
                    key={incident.id} 
                    onClick={() => navigate(`/incidents/${incident.id}`)}
                    className="hover:bg-gray-800/50 cursor-pointer transition-colors"
                  >
                    <td className="px-6 py-4">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        incident.severity === 'CRITICAL' ? 'bg-red-900 text-red-300' :
                        incident.severity === 'HIGH' ? 'bg-orange-900 text-orange-300' :
                        incident.severity === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300' :
                        'bg-green-900 text-green-300'
                      }`}>
                        {incident.severity}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-white">{incident.source_id}</td>
                    <td className="px-6 py-4">{incident.pillar}</td>
                    <td className="px-6 py-4 max-w-xs truncate text-white">{incident.violation_summary || '-'}</td>
                    <td className="px-6 py-4">
                      <div className="flex flex-wrap gap-1">
                        {(incident.pii_types_detected || []).map((t: string) => (
                          <span key={t} className="px-1.5 py-0.5 bg-red-900/30 text-red-400 text-[10px] rounded font-mono">{t.replace('IN_', '')}</span>
                        ))}
                      </div>
                    </td>
                    <td className="px-6 py-4 text-xs font-mono text-gray-400">{incident.remediation_advice?.dpdp_section || '-'}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        incident.status === 'OPEN' ? 'bg-red-900 text-red-300' :
                        incident.status === 'INVESTIGATING' ? 'bg-blue-900 text-blue-300' :
                        incident.status === 'REMEDIATED' ? 'bg-green-900 text-green-300' :
                        'bg-gray-800 text-gray-300'
                      }`}>
                        {incident.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {new Date(incident.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        
        {/* Pagination controls could go here based on data.total */}
        <div className="px-6 py-4 border-t border-gray-800 flex justify-between items-center text-sm text-gray-400">
          <span>Total: {data?.total || 0}</span>
          <div className="flex gap-2">
            <button 
              disabled={page === 1} 
              onClick={() => setPage(p => p - 1)}
              className="px-3 py-1 bg-gray-800 rounded disabled:opacity-50 text-white"
            >
              Previous
            </button>
            <button 
              disabled={!data?.items || data.items.length < 20} 
              onClick={() => setPage(p => p + 1)}
              className="px-3 py-1 bg-gray-800 rounded disabled:opacity-50 text-white"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
