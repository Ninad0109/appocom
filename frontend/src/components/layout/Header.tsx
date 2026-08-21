import { Shield } from 'lucide-react';
import { useWebSocket } from '../../hooks/useWebSocket';

interface HeaderProps {
  title: string;
}

export const Header = ({ title }: HeaderProps) => {
  const { isConnected } = useWebSocket();

  return (
    <header className="bg-gray-900 border-b border-gray-800 h-14 flex items-center justify-between px-6">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <div className="flex items-center gap-3">
        <span
          className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border ${
            isConnected
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
              : 'bg-red-500/10 text-red-400 border-red-500/20'
          }`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${isConnected ? 'bg-emerald-500 animate-pulse' : 'bg-red-500'}`} />
          {isConnected ? 'Real-Time' : 'Offline'}
        </span>
      </div>
    </header>
  );
};
