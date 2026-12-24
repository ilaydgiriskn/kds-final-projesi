const BASE = '/api'

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(BASE + path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
      body: options.body ? JSON.stringify(options.body) : undefined,
    })
  } catch {
    throw { message: 'Sunucuya ulaşılamadı. Backend (Flask) çalışıyor mu?', fields: {} }
  }
  let data = null
  try { data = await res.json() } catch { /* boş yanıt */ }
  if (!res.ok) throw { message: data?.error || 'İşlem başarısız oldu.', fields: data?.fields || {} }
  return data
}

export const api = {
  meta: () => request('/meta'),
  dashboard: () => request('/dashboard'),
  devices: () => request('/devices'),
  device: (id) => request(`/devices/${id}`),
  createDevice: (body) => request('/devices', { method: 'POST', body }),
  updateDevice: (id, body) => request(`/devices/${id}`, { method: 'PUT', body }),
  deleteDevice: (id) => request(`/devices/${id}`, { method: 'DELETE' }),
  ahp: () => request('/ahp'),
  ahpCalc: (comparisons) => request('/ahp/calculate', { method: 'POST', body: { comparisons } }),
  ahpSave: (comparisons) => request('/ahp', { method: 'PUT', body: { comparisons } }),
  analyze: (device_id, comparisons) => request('/analyses', { method: 'POST', body: { device_id, comparisons } }),
  analyses: () => request('/analyses'),
  analysis: (id) => request(`/analyses/${id}`),
  decide: (id, alternative, note) => request(`/analyses/${id}/decision`, { method: 'POST', body: { alternative, note } }),
  report: (id) => request(`/analyses/${id}/report`),
}

export const ALT_NAMES = {
  direct_sale: 'Direkt satış',
  repair_sale: 'Tamir edip satış',
  parts_sale: 'Parça olarak satış',
  donation: 'Bağış',
  recycling: 'E-atık geri dönüşümü',
}

export const fmtTL = (v) => `${Math.round(v ?? 0).toLocaleString('tr-TR')} TL`
