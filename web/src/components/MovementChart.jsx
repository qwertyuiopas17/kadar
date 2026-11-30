import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer, Legend } from 'recharts';

export default function MovementChart({ readings, rainDays = [] }) {
  if (!readings || readings.length === 0) return <p className="text-gray-400 text-sm">No readings yet</p>;

  const data = readings.map((r) => {
    const ts = r.timestamp || r.sk?.replace('READ#', '');
    const d = new Date(ts);
    return {
      date: d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' }),
      ts: d.getTime(),
      x: parseFloat(r.x || 0),
      y: parseFloat(r.y || 0),
      total: Math.sqrt(Math.pow(parseFloat(r.x || 0), 2) + Math.pow(parseFloat(r.y || 0), 2)),
    };
  }).sort((a, b) => a.ts - b.ts);

  const heavyRainDates = rainDays
    .filter(r => r.category && r.category !== 'normal')
    .map(r => r.sk?.replace('RAIN#', ''));

  return (
    <div className="bg-white rounded-xl p-4 shadow-sm border">
      <h3 className="text-sm font-semibold text-gray-700 mb-3">Movement Over Time (mm)</h3>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} unit=" mm" />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="x" stroke="#f97316" strokeWidth={2} dot={{ r: 4 }} name="X (opening)" />
          <Line type="monotone" dataKey="y" stroke="#3b82f6" strokeWidth={2} dot={{ r: 4 }} name="Y (shear)" />
          <Line type="monotone" dataKey="total" stroke="#ef4444" strokeWidth={2} strokeDasharray="5 5" dot={{ r: 3 }} name="Total" />
          <ReferenceLine y={0.5} stroke="#eab308" strokeDasharray="3 3" label={{ value: 'Watch', position: 'right', fontSize: 10 }} />
          <ReferenceLine y={1.0} stroke="#f97316" strokeDasharray="3 3" label={{ value: 'Amber', position: 'right', fontSize: 10 }} />
          <ReferenceLine y={2.0} stroke="#ef4444" strokeDasharray="3 3" label={{ value: 'Red', position: 'right', fontSize: 10 }} />
        </LineChart>
      </ResponsiveContainer>
      {heavyRainDates.length > 0 && (
        <p className="text-xs text-blue-600 mt-2">Heavy rain days: {heavyRainDates.join(', ')}</p>
      )}
    </div>
  );
}
