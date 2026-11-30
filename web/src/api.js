const API_URL = import.meta.env.VITE_API_URL || '';

async function request(path, options = {}) {
  const url = `${API_URL}${path}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || res.statusText);
  }
  return res.json();
}

export const api = {
  createBuilding: (data) => request('/buildings', { method: 'POST', body: JSON.stringify(data) }),
  getBuilding: (id) => request(`/buildings/${id}`),
  createGauge: (buildingId, data, adminToken) =>
    request(`/buildings/${buildingId}/gauges`, {
      method: 'POST',
      body: JSON.stringify(data),
      headers: { 'x-admin-token': adminToken },
    }),
  getGauge: (id) => request(`/gauges/${id}`),
  getUploadUrl: (gaugeId) =>
    request('/uploads', { method: 'POST', body: JSON.stringify({ gaugeId, contentType: 'image/jpeg' }) }),
  readGauge: (gaugeId, photoKey) =>
    request(`/gauges/${gaugeId}/read`, { method: 'POST', body: JSON.stringify({ photoKey }) }),
  saveReading: (gaugeId, data) =>
    request(`/gauges/${gaugeId}/readings`, { method: 'POST', body: JSON.stringify(data) }),
  setBaseline: (gaugeId, data) =>
    request(`/gauges/${gaugeId}/baseline`, { method: 'POST', body: JSON.stringify(data) }),
  saveObservation: (gaugeId, data) =>
    request(`/gauges/${gaugeId}/observations`, { method: 'POST', body: JSON.stringify(data) }),
  generateReport: (buildingId, lang, audience) =>
    request(`/buildings/${buildingId}/report`, {
      method: 'POST',
      body: JSON.stringify({ lang, audience }),
    }),
  seedDemo: () => request('/demo/seed'),
};
