import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api';
import LevelBadge from '../components/LevelBadge';
import MovementChart from '../components/MovementChart';

export default function GaugeHistory() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getGauge(id).then(setData).finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="text-center py-12 text-gray-500">Loading...</div>;
  if (!data) return <div className="text-gray-500">Gauge not found</div>;

  const { gauge, readings, observations, metrics } = data;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl p-4 shadow-sm border">
        <div className="flex items-center justify-between">
          <div>
            <span className="font-mono font-semibold text-lg">{id}</span>
            <LevelBadge level={metrics?.level || gauge?.level} className="ml-2" />
          </div>
          <Link to={`/g/${id}`} className="bg-orange-600 text-white px-4 py-2 rounded-lg text-sm font-medium">New Reading</Link>
        </div>
        <p className="text-sm text-gray-500 mt-1">{gauge?.location}</p>
        <p className="text-xs text-gray-400">{gauge?.element} - Installed: {gauge?.installedAt?.split('T')[0]}</p>
      </div>

      {metrics && (
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">Current Metrics</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="text-center">
              <div className="text-2xl font-bold">{metrics.movement?.toFixed(1)}</div>
              <div className="text-xs text-gray-500">Movement (mm)</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold">{metrics.rate !== null && metrics.rate !== undefined ? metrics.rate?.toFixed(2) : '-'}</div>
              <div className="text-xs text-gray-500">Rate (mm/week)</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold">{metrics.acceleration !== null && metrics.acceleration !== undefined ? `${metrics.acceleration?.toFixed(1)}x` : '-'}</div>
              <div className="text-xs text-gray-500">Acceleration</div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-bold">{metrics.rainJump?.toFixed(1)}</div>
              <div className="text-xs text-gray-500">Rain Jump (mm)</div>
            </div>
          </div>
          <p className="text-xs text-gray-500 mt-3 bg-gray-50 p-2 rounded">Rule: {metrics.rule}</p>
        </div>
      )}

      <MovementChart readings={readings} />

      <div className="bg-white rounded-xl p-4 shadow-sm border overflow-x-auto">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">Readings</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-500 border-b">
              <th className="py-2">Date</th>
              <th className="py-2">X (mm)</th>
              <th className="py-2">Y (mm)</th>
              <th className="py-2">Source</th>
              <th className="py-2">Confidence</th>
            </tr>
          </thead>
          <tbody>
            {readings?.slice().reverse().map((r, i) => (
              <tr key={i} className="border-b border-gray-100">
                <td className="py-2 text-xs">{(r.timestamp || r.sk?.replace('READ#', ''))?.split('T')[0]}</td>
                <td className="py-2 font-mono">{parseFloat(r.x).toFixed(1)}</td>
                <td className="py-2 font-mono">{parseFloat(r.y).toFixed(1)}</td>
                <td className="py-2 text-xs">{r.source}</td>
                <td className="py-2 text-xs">{r.confidence}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {observations && observations.length > 0 && (
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">Observations</h3>
          <div className="space-y-2">
            {observations.map((o, i) => (
              <div key={i} className="bg-red-50 rounded-lg p-2 text-sm">
                <span className="font-medium text-red-800">{o.type?.replace(/_/g, ' ')}</span>
                <span className="text-xs text-gray-400 ml-2">{o.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
