import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api';
import LevelBadge from '../components/LevelBadge';

export default function GaugeReading() {
  const { id } = useParams();
  const [gauge, setGauge] = useState(null);
  const [loading, setLoading] = useState(true);
  const [step, setStep] = useState('capture');
  const [photoPreview, setPhotoPreview] = useState(null);
  const [proposal, setProposal] = useState(null);
  const [x, setX] = useState(0);
  const [y, setY] = useState(0);
  const [observations, setObservations] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const fileRef = useRef();

  useEffect(() => {
    api.getGauge(id)
      .then(data => { setGauge(data); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, [id]);

  const handleCapture = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setPhotoPreview(URL.createObjectURL(file));
    setStep('analyzing');
    setError(null);

    try {
      const resized = await resizeImage(file, 1600);
      const upload = await api.getUploadUrl(id);
      await fetch(upload.url, {
        method: 'PUT',
        headers: { 'Content-Type': 'image/jpeg' },
        body: resized,
      });
      const reading = await api.readGauge(id, upload.key);
      setProposal({ ...reading, photoKey: upload.key });

      if (reading.ok) {
        setX(reading.x);
        setY(reading.y);
        setStep('confirm');
      } else {
        setError(`Please retake: ${(reading.issues || []).join(', ')}`);
        setStep('capture');
      }
    } catch (err) {
      setError(err.message);
      setStep('capture');
    }
  };

  const handleConfirm = async () => {
    setStep('saving');
    try {
      const res = await api.saveReading(id, {
        x: parseFloat(x),
        y: parseFloat(y),
        machineX: proposal?.x,
        machineY: proposal?.y,
        source: 'bedrock',
        confidence: proposal?.confidence || 'high',
        photoKey: proposal?.photoKey || '',
        deviceId: getDeviceId(),
      });
      setResult(res);
      setStep('saved');
    } catch (err) {
      setError(err.message);
      setStep('confirm');
    }
  };

  const handleManualEntry = () => {
    setProposal({ ok: true, x: 0, y: 0, confidence: 'manual', photoKey: '' });
    setStep('confirm');
  };

  const toggleObs = (type) => {
    setObservations(prev => prev.includes(type) ? prev.filter(t => t !== type) : [...prev, type]);
  };

  if (loading) return <div className="text-center py-12 text-gray-500">Loading gauge...</div>;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-xl p-4 shadow-sm border">
        <div className="flex items-center justify-between">
          <div>
            <span className="font-mono font-semibold">{id}</span>
            <LevelBadge level={gauge?.gauge?.level} className="ml-2" />
          </div>
          <Link to={`/g/${id}/history`} className="text-sm text-orange-600 underline">View history</Link>
        </div>
        <p className="text-sm text-gray-500 mt-1">{gauge?.gauge?.location}</p>
      </div>

      {error && (
        <div className="bg-red-50 text-red-700 p-4 rounded-xl">
          {error}
          <button onClick={() => setError(null)} className="ml-2 underline">Dismiss</button>
        </div>
      )}

      {step === 'capture' && (
        <div className="bg-white rounded-xl p-6 shadow-sm border text-center space-y-4">
          <h2 className="text-lg font-semibold">Take a Reading</h2>
          <p className="text-sm text-gray-500">Photograph the gauge. Hold the phone parallel to the wall, avoid glare.</p>
          <div className="flex flex-col items-center gap-3">
            <label className="bg-orange-600 text-white font-semibold py-4 px-8 rounded-xl cursor-pointer hover:bg-orange-700 transition text-lg">
              Photograph Gauge
              <input ref={fileRef} type="file" accept="image/*" capture="environment" onChange={handleCapture} className="hidden" />
            </label>
            <button onClick={handleManualEntry} className="text-sm text-gray-500 underline">Enter reading manually</button>
          </div>
        </div>
      )}

      {step === 'analyzing' && (
        <div className="bg-white rounded-xl p-6 shadow-sm border text-center space-y-4">
          {photoPreview && <img src={photoPreview} alt="Captured gauge" className="max-h-48 mx-auto rounded-lg" />}
          <div className="flex items-center justify-center gap-2">
            <div className="animate-spin h-5 w-5 border-2 border-orange-600 border-t-transparent rounded-full" />
            <span className="text-gray-600">Reading gauge with AI...</span>
          </div>
        </div>
      )}

      {step === 'confirm' && (
        <div className="bg-white rounded-xl p-6 shadow-sm border space-y-4">
          <h2 className="text-lg font-semibold">Confirm Reading</h2>
          {photoPreview && <img src={photoPreview} alt="Captured gauge" className="max-h-32 mx-auto rounded-lg" />}

          <div className="bg-blue-50 rounded-lg p-4">
            <p className="text-sm text-blue-800 font-medium">AI Read: x = {proposal?.x} mm, y = {proposal?.y} mm</p>
            <p className="text-xs text-blue-600">Confidence: {proposal?.confidence}</p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-sm font-medium text-gray-700">X (opening) mm</label>
              <div className="flex items-center gap-2 mt-1">
                <button onClick={() => setX(prev => (parseFloat(prev) - 0.5).toFixed(1))}
                  className="bg-gray-200 w-10 h-10 rounded-lg text-lg font-bold">-</button>
                <input type="number" step="0.5" value={x} onChange={e => setX(e.target.value)}
                  className="border rounded-lg px-3 py-2 w-20 text-center font-mono" />
                <button onClick={() => setX(prev => (parseFloat(prev) + 0.5).toFixed(1))}
                  className="bg-gray-200 w-10 h-10 rounded-lg text-lg font-bold">+</button>
              </div>
            </div>
            <div>
              <label className="text-sm font-medium text-gray-700">Y (shear) mm</label>
              <div className="flex items-center gap-2 mt-1">
                <button onClick={() => setY(prev => (parseFloat(prev) - 0.5).toFixed(1))}
                  className="bg-gray-200 w-10 h-10 rounded-lg text-lg font-bold">-</button>
                <input type="number" step="0.5" value={y} onChange={e => setY(e.target.value)}
                  className="border rounded-lg px-3 py-2 w-20 text-center font-mono" />
                <button onClick={() => setY(prev => (parseFloat(prev) + 0.5).toFixed(1))}
                  className="bg-gray-200 w-10 h-10 rounded-lg text-lg font-bold">+</button>
              </div>
            </div>
          </div>

          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">Observations (optional)</p>
            <div className="flex flex-wrap gap-2">
              {[
                { type: 'new_cracks', label: 'New cracks nearby' },
                { type: 'jamming_with_cracks', label: 'Doors/windows jamming' },
                { type: 'plaster_falling', label: 'Plaster falling' },
                { type: 'water_seepage', label: 'Water seepage' },
                { type: 'exposed_steel', label: 'Exposed rusted steel' },
                { type: 'sagging', label: 'Visible sagging/bulging' },
                { type: 'spalling', label: 'Concrete spalling' },
                { type: 'diagonal_crack', label: 'Diagonal crack at joint' },
              ].map(obs => (
                <button key={obs.type} onClick={() => toggleObs(obs.type)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium border transition ${
                    observations.includes(obs.type)
                      ? 'bg-red-100 border-red-300 text-red-800'
                      : 'bg-gray-100 border-gray-200 text-gray-600'
                  }`}>
                  {obs.label}
                </button>
              ))}
            </div>
          </div>

          <button onClick={handleConfirm}
            className="w-full bg-green-600 text-white font-semibold py-3 rounded-xl hover:bg-green-700 transition text-lg">
            Confirm Reading
          </button>
        </div>
      )}

      {step === 'saving' && (
        <div className="bg-white rounded-xl p-6 shadow-sm border text-center">
          <div className="animate-spin h-6 w-6 border-2 border-green-600 border-t-transparent rounded-full mx-auto mb-3" />
          <p className="text-gray-600">Saving and evaluating risk...</p>
        </div>
      )}

      {step === 'saved' && result && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl p-6 shadow-sm border text-center space-y-3">
            <h2 className="text-lg font-semibold">Reading Saved</h2>
            <LevelBadge level={result.metrics?.level} className="text-lg" />
            <p className="text-sm text-gray-600">{result.metrics?.rule}</p>
            <div className="bg-gray-50 rounded-lg p-3 text-sm text-left">
              <p>Movement: <strong>{result.metrics?.movement?.toFixed(1)} mm</strong></p>
              {result.metrics?.rate !== null && <p>Rate: <strong>{result.metrics?.rate?.toFixed(2)} mm/week</strong></p>}
              <p className="text-xs text-gray-400 mt-2">Next reading due: {result.nextDue?.split('T')[0]}</p>
            </div>
          </div>

          {result.alert && (
            <div className="bg-red-50 border-2 border-red-300 rounded-xl p-4">
              <p className="font-semibold text-red-800">Level Escalated: {result.alert.fromLevel?.toUpperCase()} to {result.alert.toLevel?.toUpperCase()}</p>
              <p className="text-sm text-red-700 mt-1">An alert notification has been sent.</p>
            </div>
          )}

          <div className="flex gap-3">
            <button onClick={() => { setStep('capture'); setPhotoPreview(null); setProposal(null); setResult(null); }}
              className="flex-1 bg-orange-100 text-orange-700 py-3 rounded-xl font-medium">
              Take Another Reading
            </button>
            <Link to={`/g/${id}/history`} className="flex-1 bg-gray-100 text-gray-700 py-3 rounded-xl font-medium text-center">
              View History
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

function resizeImage(file, maxDim) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement('canvas');
      let { width, height } = img;
      if (width > maxDim || height > maxDim) {
        if (width > height) { height = (height / width) * maxDim; width = maxDim; }
        else { width = (width / height) * maxDim; height = maxDim; }
      }
      canvas.width = width;
      canvas.height = height;
      canvas.getContext('2d').drawImage(img, 0, 0, width, height);
      canvas.toBlob(resolve, 'image/jpeg', 0.85);
    };
    img.src = URL.createObjectURL(file);
  });
}

function getDeviceId() {
  let id = localStorage.getItem('darar_device_id');
  if (!id) { id = crypto.randomUUID(); localStorage.setItem('darar_device_id', id); }
  return id;
}
