import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchRules } from '../lib/api';
import { Shield, ShieldAlert, Search } from 'lucide-react';

export const RulesPage = () => {
  const { data: rules = [], isLoading } = useQuery({
    queryKey: ['rules'],
    queryFn: fetchRules
  });
  
  const [severityFilter, setSeverityFilter] = useState<string>('ALL');
  const [searchTerm, setSearchTerm] = useState<string>('');

  const filteredRules = rules.filter((rule: any) => {
    const matchesSeverity = severityFilter === 'ALL' || rule.severity === severityFilter;
    const matchesSearch = rule.title.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          rule.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
                          rule.rule_code.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesSeverity && matchesSearch;
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4" />
          <p className="text-gray-400">Loading rules...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Header and filters */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-gray-900 p-6 rounded-2xl border border-gray-800">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Shield className="w-6 h-6 text-blue-400" />
            Compliance Rules
          </h1>
          <p className="text-sm text-gray-400 mt-1">Manage active DPDP compliance rules and monitoring configurations.</p>
        </div>
        
        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="relative flex-1 md:w-64">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
            <input 
              type="text" 
              placeholder="Search rules..." 
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full bg-gray-950 border border-gray-800 rounded-lg pl-9 pr-4 py-2 text-sm text-white focus:outline-none focus:border-blue-500/50"
            />
          </div>
          <select 
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-gray-950 border border-gray-800 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500/50"
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredRules.map((rule: any) => (
          <div key={rule.id} className="bg-gray-900 border border-gray-800 rounded-2xl p-5 hover:border-gray-700 transition-colors flex flex-col h-full">
            <div className="flex justify-between items-start mb-3">
              <span className="text-xs font-mono bg-gray-800 text-gray-300 px-2 py-1 rounded">
                {rule.rule_code}
              </span>
              <div className="flex items-center gap-2">
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                  rule.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                  rule.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                  rule.severity === 'MEDIUM' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30' :
                  'bg-gray-700 text-gray-400 border border-gray-600'
                }`}>
                  {rule.severity}
                </span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                  rule.action === 'BLOCK' ? 'bg-red-500/20 text-red-400' :
                  rule.action === 'ALERT' ? 'bg-amber-500/20 text-amber-400' :
                  rule.action === 'MASK' ? 'bg-purple-500/20 text-purple-400' :
                  'bg-blue-500/20 text-blue-400'
                }`}>
                  {rule.action}
                </span>
              </div>
            </div>
            
            <h3 className="text-white font-medium text-sm mb-2">{rule.title}</h3>
            <p className="text-gray-400 text-xs flex-1 mb-4">{rule.description}</p>
            
            <div className="mt-auto pt-4 border-t border-gray-800/50">
              <div className="flex flex-wrap gap-2 mb-3">
                {rule.target_entities?.map((entity: string) => (
                  <span key={entity} className="text-[10px] bg-gray-800 text-gray-400 px-2 py-1 rounded-full border border-gray-700">
                    {entity}
                  </span>
                ))}
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-gray-500 font-mono">{rule.framework}</span>
                <div className="flex items-center gap-1.5">
                  <div className={`w-2 h-2 rounded-full ${rule.is_active ? 'bg-emerald-500' : 'bg-gray-600'}`} />
                  <span className={rule.is_active ? 'text-emerald-400' : 'text-gray-500'}>
                    {rule.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      {filteredRules.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          <ShieldAlert className="w-12 h-12 mx-auto mb-3 opacity-20" />
          <p>No rules found matching your criteria.</p>
        </div>
      )}
    </div>
  );
};
