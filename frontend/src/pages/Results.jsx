import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ALT_NAMES } from '../api'
import { Badge, ErrorBox, Loading, PageHeader } from '../components/ui.jsx'

export default function Results() {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { api.analyses().then(setRows).catch(setError) }, [])
  if (!rows) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  return (
    <div>
      <PageHeader title="Sonuçlar ve Raporlar" subtitle="Yapılan tüm analizler ve kullanıcı kararları">
        <Link to="/analysis" className="btn-primary">Yeni Analiz</Link>
      </PageHeader>
      <div className="card p-0 overflow-x-auto">
        <table className="w-full">
          <thead><tr><th className="th">#</th><th className="th">Cihaz</th><th className="th">Tarih</th><th className="th">Sistem önerisi</th><th className="th">CR</th><th className="th">Nihai karar</th><th className="th"></th></tr></thead>
          <tbody>
            {rows.length === 0 && <tr><td className="td text-center text-slate-500" colSpan={7}>Henüz analiz yapılmadı.</td></tr>}
            {rows.map((r) => (
              <tr key={r.id}>
                <td className="td">{r.id}</td>
                <td className="td font-medium">{r.device_name}<div className="text-xs text-slate-500 font-normal">{r.device_type}</div></td>
                <td className="td">{r.created_at}</td>
                <td className="td"><Badge tone="navy">{ALT_NAMES[r.recommended]}</Badge></td>
                <td className="td">{r.cr.toFixed(3)}</td>
                <td className="td">{r.chosen ? <Badge tone="green">{ALT_NAMES[r.chosen]}</Badge> : <Badge>Onay bekliyor</Badge>}</td>
                <td className="td whitespace-nowrap">
                  <Link className="text-navy-600 hover:underline mr-3" to={`/results/${r.id}`}>Sonuç</Link>
                  <Link className="text-navy-600 hover:underline" to={`/results/${r.id}/report`}>Rapor</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
