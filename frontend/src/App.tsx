import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { DashboardPage } from './pages/DashboardPage';
import { IncidentsPage } from './pages/IncidentsPage';
import { IncidentDetailPage } from './pages/IncidentDetailPage';

const queryClient = new QueryClient();

const PageLayout = ({ children }: { children: React.ReactNode }) => {
  const location = useLocation();
  let title = 'Dashboard';
  if (location.pathname.startsWith('/incidents')) {
    title = 'Incidents';
  } else if (location.pathname.startsWith('/rules')) {
    title = 'Rules Config';
  }

  return (
    <div className="flex h-screen bg-gray-950 overflow-hidden text-gray-100">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header title={title} />
        <main className="flex-1 overflow-y-auto">
          {children}
        </main>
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
            {/* Additional routes like /rules can go here */}
          </Routes>
        </PageLayout>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
