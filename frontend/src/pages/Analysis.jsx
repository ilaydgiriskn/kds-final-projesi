import React, { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, fmtTL } from '../api'
import { Badge, ErrorBox, Loading, PageHeader, WarnBox } from '../components/ui.jsx'

const PAIRS = [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3], [2, 3]]
// Kaydırıcı: -8..8  ->  a_ij (Saaty): s>=0: s+1 ; s<0: 1/(1-s)
const toValue = (s) => (s >= 0 ? s + 1 : 1 / (1 - s))
const toSlider = (v) => (v >= 1 ? Math.round(v - 1) : -(Math.round(1 / v) - 1))

function describe(s, a, b) {
  if (s === 0) return 'Eşit önemde'
  const level = Math.abs(s) + 1
  return `${s > 0 ? a : b} ${level} kat daha önemli`
}

export default function Analysis() {
  const [params] = useSearchParams()
  const nav = useNavigate()
  const [devices, setDevices] = useState(null)
  const [deviceId, setDeviceId] = useState(params.get('device') || '')
  const [sliders, setSliders] = useState(null)
  const [ahp, setAhp] = useState(null)
  const [error, setError] = useState(null)
  const [info, setInfo] = useState(null)
  const [busy, setBusy] = useState(false)
  const timer = useRef(null)

  useEffect(() => {
    api.devices().then(setDevices).catch(setError)
    api.ahp().then((r) => {
      setAhp(r)
      const s = {}
      PAIRS.forEach(([i, j]) => { s[`${i}-${j}`] = toSlider(r.comparisons[`${i}-${j}`]) })
      setSliders(s)
    }).catch(setError)
  }, [])

  const comparisons = (s) => Object.fromEntries(Object.entries(s).map(([k, v]) => [k, toValue(v)]))

  const change = (key, val) => {
    const next = { ...sliders, [key]: Number(val) }
    setSliders(next); setInfo(null)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => api.ahpCalc(comparisons(next)).then(setAhp).catch(setError), 150)
  }

  const saveWeights = async () => {
    try { setAhp(await api.ahpSave(comparisons(sliders))); setInfo('Kriter ağırlıkları kaydedildi.'); setError(null) } catch (e) { setError(e) }
  }

  const run = async () => {
    if (!deviceId) { setError({ message: 'Lütfen analiz edilecek cihazı seçiniz.' }); return }
    setBusy(true); setError(null)
    try {
      const r = await api.analyze(deviceId, comparisons(sliders))
      nav(`/results/${r.id}`)
    } catch (e) { setError(e) } finally { setBusy(false) }
  }

  if (!devices || !sliders || !ahp) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  const names = ahp.criteria.map((c) => c.name)
  const chart = names.map((n, i) => ({ name: n, weight: +(ahp.weights[i] * 100).toFixed(1) }))
  const dev = devices.find((d) => String(d.id) === String(deviceId))

  return (
    <div>
      <PageHeader title="Karar Analizi" subtitle="Cihazı seçin, kriter önemlerini belirleyin ve AHP + TOPSIS analizini çalıştırın." />
      <ErrorBox error={error} />
      {info && <div className="rounded-lg border border-emerald-200 bg-emerald-50 text-emerald-800 text-sm px-4 py-3 mb-4">{info}</div>}

      <div className="card mb-4">
        <label className="label">1. Cihaz seçin</label>
        <select className="input max-w-xl" value={deviceId} onChange={(e) => setDeviceId(e.target.value)}>
          <option value="">— Cihaz seçiniz —</option>
          {devices.map((d) => <option key={d.id} value={d.id}>{d.name} ({d.brand_model})</option>)}
        </select>
        {dev && (
          <div className="mt-3 text-sm text-slate-600 flex flex-wrap gap-x-6 gap-y-1">
            <span>Tür: <b>{dev.device_type}</b></span><span>Yaş: <b>{dev.age}</b></span>
            <span>Arıza: <b>{dev.fault_status}</b></span><span>Piyasa değeri: <b>{fmtTL(dev.market_value)}</b></span>
            <span>Tamir: <b>{fmtTL(dev.repair_cost)} / {dev.repair_days} gün</b></span>
          </div>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-5">
        <div className="card lg:col-span-3">
          <h2 className="font-semibold text-navy-800">2. Kriter önem karşılaştırmaları (AHP)</h2>
          <p className="text-sm text-slate-500 mb-4">Her kriter çiftinde hangisinin daha önemli olduğunu Saaty ölçeği (1–9) ile belirleyin.</p>
          <div className="space-y-5">
            {PAIRS.map(([i, j]) => {
              const key = `${i}-${j}`
              return (
                <div key={key}>
                  <div className="flex justify-between text-sm font-medium text-navy-800">
                    <span>{names[i]}</span><span>{names[j]}</span>
                  </div>
                  <input type="range" min={-8} max={8} step={1} value={sliders[key]} onChange={(e) => change(key, e.target.value)} className="w-full accent-navy-700" />
                  <div className="text-xs text-center text-slate-500">{describe(sliders[key], names[i], names[j])}</div>
                </div>
              )
            })}
          </div>
          <div className="flex gap-2 mt-5">
            <button className="btn-secondary" onClick={saveWeights}>Ağırlıkları kaydet</button>
          </div>
        </div>

        <div className="card lg:col-span-2">
          <h2 className="font-semibold text-navy-800 mb-2">Hesaplanan ağırlıklar</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={chart} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" unit="%" domain={[0, 100]} />
              <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v) => `%${v}`} />
              <Bar dataKey="weight" fill="#1f3a78" name="Ağırlık" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="mt-3 text-sm space-y-1">
            <div>λmax: <b>{ahp.lambda_max.toFixed(4)}</b></div>
            <div>Tutarlılık göstergesi (CI): <b>{ahp.ci.toFixed(4)}</b></div>
            <div>Tutarlılık oranı (CR): <b>{ahp.cr.toFixed(4)}</b> {ahp.consistent ? <Badge tone="green">Tutarlı</Badge> : <Badge tone="red">Tutarsız</Badge>}</div>
          </div>
          {ahp.warning && <div className="mt-3"><WarnBox>{ahp.warning}</WarnBox></div>}
        </div>
      </div>

      <div className="mt-6">
        <button className="btn-primary !px-6 !py-3" onClick={run} disabled={busy}>{busy ? 'Analiz yapılıyor…' : 'Analizi Çalıştır'}</button>
      </div>
    </div>
  )
}
