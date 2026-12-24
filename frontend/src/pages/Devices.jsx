import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, ALT_NAMES, fmtTL } from '../api'
import { Badge, ErrorBox, Loading, PageHeader, faultTone, statusTone } from '../components/ui.jsx'

export default function Devices() {
  const [devices, setDevices] = useState(null)
  const [error, setError] = useState(null)
  const [q, setQ] = useState('')
  const nav = useNavigate()
  const load = () => api.devices().then(setDevices).catch(setError)
  useEffect(() => { load() }, [])

  const remove = async (d) => {
    if (!window.confirm(`"${d.name}" cihazı ve tüm analizleri silinecek. Emin misiniz?`)) return
    try { await api.deleteDevice(d.id); load() } catch (e) { setError(e) }
  }

  if (!devices) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  const list = devices.filter((d) => `${d.name} ${d.brand_model} ${d.device_type}`.toLowerCase().includes(q.toLowerCase()))
  return (
    <div>
      <PageHeader title="Cihazlarım" subtitle={`${devices.length} kayıtlı cihaz`}>
        <Link to="/devices/new" className="btn-primary">+ Yeni Cihaz</Link>
      </PageHeader>
      <ErrorBox error={error} />
      <input className="input max-w-sm mb-4" placeholder="Cihaz ara…" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="card p-0 overflow-x-auto">
        <table className="w-full">
          <thead><tr>
            <th className="th">Cihaz</th><th className="th">Tür</th><th className="th">Yaş</th><th className="th">Arıza</th>
            <th className="th">Piyasa değeri</th><th className="th">Durum</th><th className="th">Karar</th><th className="th">İşlemler</th>
          </tr></thead>
          <tbody>
            {list.length === 0 && <tr><td className="td text-center text-slate-500" colSpan={8}>Kayıt bulunamadı.</td></tr>}
            {list.map((d) => (
              <tr key={d.id}>
                <td className="td"><div className="font-medium">{d.name}</div><div className="text-xs text-slate-500">{d.brand_model}</div></td>
                <td className="td">{d.device_type}</td>
                <td className="td">{d.age} yıl</td>
                <td className="td"><Badge tone={faultTone(d.fault_status)}>{d.fault_status}</Badge></td>
                <td className="td">{fmtTL(d.market_value)}</td>
                <td className="td"><Badge tone={statusTone(d.status)}>{d.status}</Badge></td>
                <td className="td">{d.decision ? ALT_NAMES[d.decision] : d.recommended ? <span className="text-slate-500">Öneri: {ALT_NAMES[d.recommended]}</span> : '—'}</td>
                <td className="td whitespace-nowrap">
                  <div className="flex gap-2">
                    <button className="btn-primary !py-1" onClick={() => nav(`/analysis?device=${d.id}`)}>Analiz</button>
                    {d.latest_analysis_id && <Link className="btn-secondary !py-1" to={`/results/${d.latest_analysis_id}`}>Sonuç</Link>}
                    <Link className="btn-secondary !py-1" to={`/devices/${d.id}/edit`}>Düzenle</Link>
                    <button className="btn-danger !py-1" onClick={() => remove(d)}>Sil</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
