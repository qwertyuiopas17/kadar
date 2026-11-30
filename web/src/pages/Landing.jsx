import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';

export default function Landing() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [demoResult, setDemoResult] = useState(null);

  const seedDemo = async () => {
    setLoading(true);
    try {
      const result = await api.seedDemo();
      setDemoResult(result);
      navigate(`/b/${result.buildingId}`);
    } catch (e) {
      alert('Error: ' + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="text-center py-8">
        <h1 className="text-4xl font-bold text-gray-900 mb-2">Darar <span className="text-orange-600">(crack)</span></h1>
        <p className="text-lg text-gray-600 max-w-2xl mx-auto">
          Crack-detection models ask <em>&quot;is there a crack?&quot;</em> &mdash; every old building already knows that.
          Darar asks <strong>&quot;is it moving, and how fast?&quot;</strong>
        </p>
      </div>

      <div className="grid grid-cols-3 gap-4 text-center">
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="text-3xl font-bold text-red-600">8,756</div>
          <div className="text-xs text-gray-500 mt-1">Deaths from collapses in India (2018-2022)</div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="text-3xl font-bold text-orange-600">Rs 3</div>
          <div className="text-xs text-gray-500 mt-1">Per building per month</div>
        </div>
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="text-3xl font-bold text-green-600">20s</div>
          <div className="text-xs text-gray-500 mt-1">Per reading, no app needed</div>
        </div>
      </div>

      <div className="bg-white rounded-xl p-6 shadow-sm border">
        <h2 className="text-lg font-semibold mb-4">How it works</h2>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[
            { icon: '\uD83D\uDCD0', title: 'Install gauge', desc: 'Fix a Rs 300 tell-tale gauge across the crack' },
            { icon: '\uD83D\uDCF1', title: 'Scan & photo', desc: 'Any resident scans the QR code and photographs the gauge' },
            { icon: '\uD83E\uDD16', title: 'AI reads it', desc: 'Amazon Bedrock reads the crosshair position to +/-0.5mm' },
            { icon: '\uD83D\uDCCA', title: 'Track & alert', desc: 'Deterministic rules track movement, rate, rain response & escalate' },
          ].map((s, i) => (
            <div key={i} className="text-center">
              <div className="text-3xl mb-2">{s.icon}</div>
              <div className="font-medium text-sm">{s.title}</div>
              <div className="text-xs text-gray-500 mt-1">{s.desc}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-4 justify-center">
        <button
          onClick={seedDemo}
          disabled={loading}
          className="bg-orange-600 hover:bg-orange-700 text-white font-semibold py-3 px-8 rounded-xl shadow-lg transition disabled:opacity-50 text-lg"
        >
          {loading ? 'Setting up...' : 'Try the Demo Building'}
        </button>
      </div>

      {demoResult && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 text-sm">
          <p className="font-semibold text-yellow-800">SYNTHETIC DEMO DATA</p>
          <p className="text-yellow-700 mt-1">{demoResult.message}</p>
        </div>
      )}

      <div className="bg-gray-800 text-white rounded-xl p-6">
        <h2 className="text-lg font-semibold mb-3">Why this matters</h2>
        <div className="space-y-2 text-sm text-gray-300">
          <p><strong>Kurla 2022:</strong> Two audits disagreed. 19 died. Nobody measured movement.</p>
          <p><strong>Sadaf Manzil 2005:</strong> Passed inspection 3 days before collapse. 11 died.</p>
          <p><strong>Surfside 2021:</strong> Deterioration was documented but not tracked as a rate of change. 98 died.</p>
          <p className="text-orange-400 mt-3">Inspections show one day. Darar measures the trend.</p>
        </div>
      </div>
    </div>
  );
}
