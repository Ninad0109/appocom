import { useQuery, useQueryClient } from '@tanstack/react-query';
import { fetchDashboardStats, fetchIncidents } from '../lib/api';
import { useWebSocket } from './useWebSocket';
import { useEffect } from 'react';

export const useRealtimeCompliance = () => {
  const queryClient = useQueryClient();
  const { isConnected, lastMessage } = useWebSocket();

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: fetchDashboardStats,
  });

  const { data: incidents, isLoading: incidentsLoading } = useQuery({
    queryKey: ['incidents'],
    queryFn: () => fetchIncidents({ per_page: 20 }),
  });

  useEffect(() => {
    if (lastMessage && lastMessage.type === 'violation') {
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
      
      queryClient.setQueryData(['incidents'], (oldData: any) => {
        if (!oldData || !oldData.items) return oldData;
        const raw = lastMessage.payload || {};
        const formattedIncident = {
          id: raw.incident_id || raw.id || `inc-${Date.now()}`,
          event_id: raw.event_id || null,
          source_id: raw.source_id || 'unknown',
          pillar: raw.pillar || 'PII_LEAKAGE',
          severity: raw.severity || 'HIGH',
          status: raw.status || 'OPEN',
          violation_summary: raw.violation_summary || raw.summary || 'Violation detected',
          pii_types_detected: raw.pii_types_detected || [],
          redacted_snippet: raw.redacted_snippet || null,
          remediation_advice: raw.remediation_advice || null,
          created_at: raw.created_at || new Date().toISOString(),
          updated_at: raw.updated_at || new Date().toISOString(),
        };
        return {
          ...oldData,
          items: [formattedIncident, ...oldData.items.filter((i: any) => i.id !== formattedIncident.id)].slice(0, 20),
          total: (oldData.total || oldData.items.length) + 1,
        };
      });
    }
  }, [lastMessage, queryClient]);

  return {
    stats,
    incidents,
    isConnected,
    isLoading: statsLoading || incidentsLoading,
  };
};
