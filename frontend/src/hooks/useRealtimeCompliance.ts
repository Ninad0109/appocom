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
        return {
          ...oldData,
          items: [lastMessage.payload, ...oldData.items].slice(0, 20),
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
