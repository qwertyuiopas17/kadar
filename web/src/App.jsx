import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Landing from './pages/Landing';
import BuildingDashboard from './pages/BuildingDashboard';
import GaugeReading from './pages/GaugeReading';
import GaugeHistory from './pages/GaugeHistory';
import Report from './pages/Report';

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <nav className="bg-white shadow-sm border-b border-gray-200">
          <div className="max-w-4xl mx-auto px-4 py-3 flex items-center gap-3">
            <a href="/" className="text-2xl font-bold text-orange-600">Darar</a>
            <span className="text-sm text-gray-500">Crack Movement Monitor</span>
          </div>
        </nav>
        <main className="max-w-4xl mx-auto px-4 py-6">
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/b/:id" element={<BuildingDashboard />} />
            <Route path="/g/:id" element={<GaugeReading />} />
            <Route path="/g/:id/history" element={<GaugeHistory />} />
            <Route path="/b/:id/report" element={<Report />} />
          </Routes>
        </main>
        <footer className="text-center text-xs text-gray-400 py-4 border-t mt-8">
          <p>Darar is a monitoring tool, not a structural assessment. Always consult a qualified structural engineer.</p>
        </footer>
      </div>
    </BrowserRouter>
  );
}
