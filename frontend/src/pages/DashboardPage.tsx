import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from 'recharts';
import { useRealtimeCompliance } from '../hooks/useRealtimeCompliance';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

export const DashboardPage = () => {
  const { stats, incidents, isLoading } = useRealtimeCompliance();

  if (isLoading) return <div className="p-6 text-white">Loading...</div>;

  const score = stats?.compliance_score ?? 100;
  let scoreColor = 'text-green-500';
  if (score < 70) scoreColor = 'text-red-500';
  else if (score < 90) scoreColor = 'text-yellow-500';

  const piiData = stats?.violations_by_pii_type 
    ? Object.entries(stats.violations_by_pii_type).map(([name, value]) => ({ name, value }))
    : [];

  const pillarData = stats?.violations_by_pillar
    ? Object.entries(stats.violations_by_pillar).map(([name, value]) => ({ name, value }))
    : [];

  return (
    <div className="p-6 space-y-6 bg-gray-950 min-h-screen">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-gray-400 text-sm font-medium">Compliance Score</h3>
          <p className={`text-3xl font-bold mt-2 ${scoreColor}`}>{score.toFixed(1)}%</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-gray-400 text-sm font-medium">Total Violations</h3>
          <p className="text-3xl font-bold mt-2 text-white">{stats?.total_violations ?? 0}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-gray-400 text-sm font-medium">Open Incidents</h3>
          <p className="text-3xl font-bold mt-2 text-white">{stats?.open_incidents ?? 0}</p>
        </div>
        <div className="bg-red-900/20 border border-red-900/50 rounded-xl p-6">
          <h3 className="text-red-400 text-sm font-medium">Critical Incidents</h3>
          <p className="text-3xl font-bold mt-2 text-red-500">{stats?.critical_incidents ?? 0}</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4">PII Type Breakdown</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={piiData} cx="50%" cy="50%" innerRadius={60} outerRadius={80} paddingAngle={5} dataKey="value">
                  {piiData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <RechartsTooltip contentStyle={{ backgroundColor: '#1f2937', borderColor: '#374151' }} itemStyle={{ color: '#fff' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h3 className="text-white font-medium mb-4">Pillar Breakdown</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={pillarData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="name" stroke="#9ca3af" fontSize={12} tickLine={false} />
                <YAxis stroke="#9ca3af" fontSize={12} tickLine={false} />
                <RechartsTooltip contentStyle={{ backgroundColor: '#1f2937', borderColor: '#374151' }} itemStyle={{ color: '#fff' }} cursor={{fill: '#374151', opacity: 0.4}} />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Live Event Feed */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h3 className="text-white font-medium mb-4">Live Event Feed</h3>
        <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2">
          {incidents?.items?.map((incident: any) => (
            <div key={incident.id} className="bg-gray-800 rounded-lg p-4 flex items-start gap-4">
              <span className={`px-2 py-1 rounded text-xs font-medium shrink-0 ${
                incident.severity === 'CRITICAL' ? 'bg-red-900 text-red-300' :
                incident.severity === 'HIGH' ? 'bg-orange-900 text-orange-300' :
                incident.severity === 'MEDIUM' ? 'bg-yellow-900 text-yellow-300' :
                'bg-green-900 text-green-300'
              }`}>
                {incident.severity}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">{incident.summary || `${incident.pillar} Violation`}</p>
                <p className="text-xs text-gray-400 mt-1">Source: {incident.source_service}</p>
              </div>
              <div className="text-xs text-gray-500 whitespace-nowrap">
                {new Date(incident.created_at).toLocaleTimeString()}
              </div>
            </div>
          ))}
          {(!incidents?.items || incidents.items.length === 0) && (
            <div className="text-gray-400 text-sm text-center py-4">No recent events</div>
          )}
        </div>
      </div>
    </div>
  );
};
