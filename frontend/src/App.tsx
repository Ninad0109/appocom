import { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { DashboardPage } from './pages/DashboardPage';
import { IncidentsPage } from './pages/IncidentsPage';
import { IncidentDetailPage } from './pages/IncidentDetailPage';
import { RulesPage } from './pages/RulesPage';
import { AIChatPage } from './pages/AIChatPage';
import { MaskingMonitorPage } from './pages/MaskingMonitorPage';
import { AIChatPanel } from './components/AIChatPanel';
import { Brain } from 'lucide-react';

const queryClient = new QueryClient();

const PageLayout = ({ children }: { children: React.ReactNode }) => {
  const location = useLocation();
  const [isAiOpen, setIsAiOpen] = useState(false);
  
  let title = 'Dashboard';
  if (location.pathname.startsWith('/incidents')) {
    title = 'Incidents';
  } else if (location.pathname.startsWith('/rules')) {
    title = 'Rules Config';
  } else if (location.pathname.startsWith('/ai-agent')) {
    title = 'AI Compliance Advisor';
  } else if (location.pathname.startsWith('/masking')) {
    title = 'Live Masking Monitor';
  }

  return (
    <div className="flex h-screen bg-gray-950 overflow-hidden text-gray-100">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0 relative">
        <Header title={title} />
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>

        {/* Floating AI Button (only when not on full AI page) */}
        {!location.pathname.startsWith('/ai-agent') && (
          <button
            onClick={() => setIsAiOpen(true)}
            className={`absolute bottom-6 right-6 p-4 bg-purple-600 hover:bg-purple-500 text-white rounded-full shadow-lg shadow-purple-900/50 transition-all z-40 ${isAiOpen ? 'scale-0' : 'scale-100'}`}
            title="Quick AI Assist"
          >
            <Brain className="w-6 h-6" />
          </button>
        )}

        {/* AI Chat Drawer */}
        <AIChatPanel isOpen={isAiOpen} onClose={() => setIsAiOpen(false)} />
      </div>
    </div>
  );
};

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <PageLayout>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/incidents" element={<IncidentsPage />} />
            <Route path="/incidents/:id" element={<IncidentDetailPage />} />
            <Route path="/rules" element={<RulesPage />} />
            <Route path="/ai-agent" element={<AIChatPage />} />
            <Route path="/masking" element={<MaskingMonitorPage />} />
          </Routes>
        </PageLayout>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
