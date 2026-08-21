import { useWebSocket } from '../../hooks/useWebSocket';

interface HeaderProps {
  title: string;
}

export const Header = ({ title }: HeaderProps) => {
  const { isConnected } = useWebSocket();

  return (
    <header className="bg-gray-900 border-b border-gray-800 h-16 flex items-center justify-between px-6">
      <h2 className="text-xl font-semibold text-white">{title}</h2>
      <div className="flex items-center">
        <span
          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
            isConnected ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'
          }`}
        >
          {isConnected ? 'Live' : 'Offline'}
        </span>
      </div>
    </header>
  );
};
