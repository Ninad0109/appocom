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
  // Normalize: backend returns {incidents: [...], total, page}
  // Frontend expects {items: [...], total, page}
  const data = response.data;
  return {
    items: data.incidents || data.items || [],
    total: data.total || 0,
    page: data.page || 1,
  };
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

export const ingestEvent = async (event: {
  source_id: string;
  event_type: string;
  payload: Record<string, any>;
  purpose_id?: string;
}) => {
  const response = await api.post('/events/ingest', event);
  return response.data;
};

export const ingestViaPi = async (event: {
  source_id: string;
  event_type: string;
  payload: Record<string, any>;
  purpose_id?: string;
}) => {
  // Post directly to Pi Edge Gateway at port 8080 (or localhost:8080)
  const piHost = window.location.hostname;
  const targetUrl = `http://${piHost === 'localhost' ? '10.119.232.181' : piHost}:8080/collect`;
  const response = await axios.post(targetUrl, event, { timeout: 5000 });
  return response.data;
};

export const explainViolation = async (type: string) => {
  const response = await api.get(`/ai/explain/${type}`);
  return response.data;
};

export default api;
