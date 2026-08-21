import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
});

export const fetchDashboardStats = async () => {
  const response = await api.get('/dashboard/stats');
  return response.data;
};

export const fetchIncidents = async (params?: Record<string, any>) => {
  const response = await api.get('/incidents', { params });
  return response.data;
};

export const fetchIncident = async (id: string) => {
  const response = await api.get(`/incidents/${id}`);
  return response.data;
};

export const updateIncident = async (id: string, body: Record<string, any>) => {
  const response = await api.patch(`/incidents/${id}`, body);
  return response.data;
};

export const fetchRules = async () => {
  const response = await api.get('/rules');
  return response.data;
};

export const getRemediation = async (type: string) => {
  const response = await api.get(`/remediation/${type}`);
  return response.data;
};

export default api;
