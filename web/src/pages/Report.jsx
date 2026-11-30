import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api';

export default function Report() {
  const { id } = useParams();
  const [lang, setLang] = useState('en');
  const [audience, setAudience] = useState('committee');
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const generate = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.generateReport(id, lang, audience);
      setReport(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const shareWhatsApp = () => {
    const text = encodeURIComponent(report?.text?.substring(0, 500) || '');
    window.open(`https://wa.me/?text=${text}`, '_blank');
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl p-6 shadow-sm border">
        <h1 className="text-xl font-bold mb-4">Generate Report</h1>

        <div className="grid grid-cols-2 gap-4 mb-4">
          <div>
            <label className="text-sm font-medium text-gray-700">Language</label>
            <div className="flex gap-2 mt-1">
              {[{ v: 'en', l: 'English' }, { v: 'hi', l: 'Hindi' }, { v: 'mr', l: 'Marathi' }].map(o => (
                <button key={o.v} onClick={() => setLang(o.v)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium border transition ${
                    lang === o.v ? 'bg-orange-100 border-orange-300 text-orange-800' : 'bg-gray-100 text-gray-600'
                  }`}>{o.l}</button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Audience</label>
            <div className="flex gap-2 mt-1">
              {[{ v: 'committee', l: 'Society Committee' }, { v: 'ward', l: 'Ward Office' }].map(o => (
                <button key={o.v} onClick={() => setAudience(o.v)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium border transition ${
                    audience === o.v ? 'bg-orange-100 border-orange-300 text-orange-800' : 'bg-gray-100 text-gray-600'
                  }`}>{o.l}</button>
              ))}
            </div>
          </div>
        </div>

        <button onClick={generate} disabled={loading}
          className="bg-gray-800 text-white py-3 px-8 rounded-xl font-medium hover:bg-gray-900 transition disabled:opacity-50">
          {loading ? 'Generating...' : 'Generate Report'}
        </button>
      </div>

      {error && <div className="bg-red-50 text-red-700 p-4 rounded-xl">{error}</div>}

      {report && (
        <div className="bg-white rounded-xl p-6 shadow-sm border space-y-4">
          <h2 className="text-lg font-semibold">Report</h2>
          <div className="bg-gray-50 rounded-lg p-4 whitespace-pre-wrap text-sm font-mono leading-relaxed">{report.text}</div>

          {report.audioUrl && (
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-2">Audio</h3>
              <audio controls src={report.audioUrl} className="w-full" />
            </div>
          )}

          <div className="flex gap-3">
            <button onClick={() => window.print()} className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium">
              Print
            </button>
            <button onClick={shareWhatsApp} className="bg-green-100 text-green-700 px-4 py-2 rounded-lg text-sm font-medium">
              Share on WhatsApp
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
