import { Link, useLocation } from 'react-router-dom';
import { BarChart3, AlertTriangle, Shield, Brain, Lock, Activity, Eye } from 'lucide-react';
import { useWebSocket } from '../../hooks/useWebSocket';

export const Sidebar = () => {
  const location = useLocation();
  const { isConnected } = useWebSocket();

  const links = [
    { name: 'Dashboard', path: '/', icon: BarChart3 },
    { name: 'Incidents', path: '/incidents', icon: AlertTriangle },
    { name: 'Rules', path: '/rules', icon: Shield },
    { name: 'AI Compliance', path: '/ai-agent', icon: Brain },
    { name: 'Masking Monitor', path: '/masking', icon: Eye },
  ];

  return (
    <div className="w-64 h-screen bg-gray-900 text-white flex flex-col border-r border-gray-800">
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="bg-blue-500/20 p-2 rounded-lg">
            <Shield className="w-6 h-6 text-blue-400" />
          </div>
          <div>
            <h1 className="text-lg font-bold">Privacy Sentinel</h1>
            <p className="text-xs text-gray-500">DPDPA Monitor</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        <p className="px-3 text-xs text-gray-600 font-semibold uppercase tracking-wider mb-2">Monitor</p>
        {links.map((link) => {
          const Icon = link.icon;
          const isActive = location.pathname === link.path || (link.path !== '/' && location.pathname.startsWith(link.path));
          
          return (
            <Link
              key={link.path}
              to={link.path}
              className={`flex items-center px-3 py-2.5 rounded-lg transition-colors text-sm ${
                isActive ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20' : 'text-gray-400 hover:bg-gray-800 hover:text-white'
              }`}
            >
              <Icon className="w-4 h-4 mr-3" />
              {link.name}
            </Link>
          );
        })}

        <p className="px-3 text-xs text-gray-600 font-semibold uppercase tracking-wider mt-6 mb-2">Security</p>
        <div className="flex items-center px-3 py-2.5 rounded-lg text-sm text-gray-500">
          <Lock className="w-4 h-4 mr-3" />
          <div>
            <span className="text-gray-400">AES-256-GCM</span>
            <p className="text-xs text-gray-600">Field Encryption</p>
          </div>
        </div>
        <div className="flex items-center px-3 py-2.5 rounded-lg text-sm text-gray-500">
          <Brain className="w-4 h-4 mr-3" />
          <div>
            <span className="text-gray-400">AI Agent</span>
            <p className="text-xs text-gray-600">RAG + GPT-4o-mini</p>
          </div>
        </div>
      </nav>

      <div className="p-4 border-t border-gray-800 space-y-3">
        <div className="flex items-center text-sm text-gray-400">
          <Activity className="w-4 h-4 mr-2" />
          <div
            className={`w-2 h-2 rounded-full mr-2 ${
              isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'
            }`}
          />
          {isConnected ? 'Live' : 'Offline'}
        </div>
        <p className="text-xs text-gray-600">v1.0 • MIT Hackathon 2026</p>
      </div>
    </div>
  );
};
