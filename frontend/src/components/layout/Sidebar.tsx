import { Link, useLocation } from 'react-router-dom';
import { BarChart3, AlertTriangle, Shield } from 'lucide-react';
import { useWebSocket } from '../../hooks/useWebSocket';

export const Sidebar = () => {
  const location = useLocation();
  const { isConnected } = useWebSocket();

  const links = [
    { name: 'Dashboard', path: '/', icon: BarChart3 },
    { name: 'Incidents', path: '/incidents', icon: AlertTriangle },
    { name: 'Rules', path: '/rules', icon: Shield },
  ];

  return (
    <div className="w-64 h-screen bg-gray-900 text-white flex flex-col">
      <div className="p-6">
        <h1 className="text-xl font-bold">Privacy Sentinel</h1>
      </div>
      <nav className="flex-1 px-4 space-y-2">
        {links.map((link) => {
          const Icon = link.icon;
          const isActive = location.pathname === link.path || (link.path !== '/' && location.pathname.startsWith(link.path));
          
          return (
            <Link
              key={link.path}
              to={link.path}
              className={`flex items-center px-4 py-3 rounded-lg transition-colors ${
                isActive ? 'bg-gray-800 text-white' : 'text-gray-400 hover:bg-gray-800 hover:text-white'
              }`}
            >
              <Icon className="w-5 h-5 mr-3" />
              {link.name}
            </Link>
          );
        })}
      </nav>
      <div className="p-6 border-t border-gray-800">
        <div className="flex items-center text-sm text-gray-400">
          <div
            className={`w-2 h-2 rounded-full mr-2 ${
              isConnected ? 'bg-green-500' : 'bg-red-500'
            }`}
          />
          {isConnected ? 'Connected' : 'Disconnected'}
        </div>
      </div>
    </div>
  );
};
