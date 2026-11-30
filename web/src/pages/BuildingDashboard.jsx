import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api';
import LevelBadge from '../components/LevelBadge';

export default function BuildingDashboard() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.getBuilding(id)
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="text-center py-12 text-gray-500">Loading building data...</div>;
  if (error) return <div className="bg-red-50 text-red-700 p-4 rounded-xl">{error}</div>;
  if (!data) return <div className="text-gray-500">Building not found</div>;

  const { building, gauges, rain, alerts } = data;
  const heavyRain = rain?.filter(r => r.category && r.category !== 'normal') || [];

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl p-6 shadow-sm border">
        <h1 className="text-xl font-bold">{building.name}</h1>
        <p className="text-sm text-gray-500 mt-1">{building.address}</p>
        <div className="flex gap-4 mt-3 text-sm text-gray-600">
          <span>Built ~{building.yearBuilt}</span>
          <span>{building.floors} floors</span>
          <span>Ward {building.ward}</span>
        </div>
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-3">Gauges</h2>
        <div className="space-y-3">
          {gauges?.map(g => (
            <div key={g.gaugeId} className="bg-white rounded-xl p-4 shadow-sm border flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-semibold">{g.gaugeId}</span>
                  <LevelBadge level={g.level} />
                </div>
                <p className="text-sm text-gray-500 mt-1">{g.location}</p>
                <p className="text-xs text-gray-400">{g.element}</p>
              </div>
              <div className="flex gap-2">
                <Link to={`/g/${g.gaugeId}`}
                  className="bg-orange-100 text-orange-700 px-4 py-2 rounded-lg text-sm font-medium hover:bg-orange-200 transition">
                  Read
                </Link>
                <Link to={`/g/${g.gaugeId}/history`}
                  className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-200 transition">
                  History
                </Link>
              </div>
            </div>
          ))}
          {(!gauges || gauges.length === 0) && (
            <p className="text-gray-400 text-sm">No gauges installed yet.</p>
          )}
        </div>
      </div>

      {alerts && alerts.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold mb-3">Recent Alerts</h2>
          <div className="space-y-2">
            {alerts.slice(0, 5).map((a, i) => (
              <div key={i} className="bg-red-50 border border-red-200 rounded-xl p-3 text-sm">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-red-800">
                    {a.fromLevel?.toUpperCase()} &rarr; {a.toLevel?.toUpperCase()}
                  </span>
                  <span className="text-gray-500 text-xs">{a.gaugeId}</span>
                </div>
                <p className="text-red-700 mt-1">{a.rule}</p>
                <p className="text-xs text-gray-400 mt-1">{a.notifiedAt}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {rain && rain.length > 0 && (
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Rainfall (Last 30 Days)</h3>
          <div className="flex gap-1 items-end h-16">
            {rain.map((r, i) => {
              const mm = parseFloat(r.mm || 0);
              const h = Math.min(mm / 2, 60);
              const color = r.category === 'normal' ? 'bg-blue-200' : r.category === 'heavy' ? 'bg-blue-500' : 'bg-blue-700';
              return (
                <div key={i} className={`${color} rounded-t`} style={{ width: '8px', height: `${Math.max(h, 2)}px` }}
                  title={`${r.sk?.replace('RAIN#', '')}: ${mm}mm (${r.category})`} />
              );
            })}
          </div>
          {heavyRain.length > 0 && (
            <p className="text-xs text-blue-600 mt-2">Heavy rain: {heavyRain.map(r => r.sk?.replace('RAIN#', '')).join(', ')}</p>
          )}
        </div>
      )}

      <div className="flex gap-3">
        <Link to={`/b/${id}/report`}
          className="bg-gray-800 text-white px-6 py-3 rounded-xl font-medium hover:bg-gray-900 transition">
          Generate Report
        </Link>
      </div>
    </div>
  );
}
