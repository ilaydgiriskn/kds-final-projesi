import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, fmtTL } from '../api'
import { Badge, ErrorBox, Loading, PageHeader } from '../components/ui.jsx'

export default function Report() {
  const { id } = useParams()
  const [r, setR] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { api.report(id).then(setR).catch(setError) }, [id])
  if (!r) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  const d = r.device
  const info = [
    ['Cihaz adı', d.name], ['Tür', d.device_type], ['Marka / model', d.brand_model], ['Yaş', `${d.age} yıl`],
    ['Kozmetik durum', `${d.cosmetic_condition}/5`], ['Donanım durumu', `${d.hardware_condition}/5`],
    ['Arıza durumu', d.fault_status], ['Piyasa değeri', fmtTL(d.market_value)],
    ['Tamir maliyeti', fmtTL(d.repair_cost)], ['Tamir süresi', `${d.repair_days} gün`],
  ]
  return (
    <div className="max-w-5xl">
      <PageHeader title="Karar Raporu" subtitle={`Rapor no: ${r.analysis_id} • ${r.created_at}`}>
        <Link to={`/results/${id}`} className="btn-secondary">Sonuca dön</Link>
        <button className="btn-primary" onClick={() => window.print()}>Yazdır / PDF</button>
      </PageHeader>

      <section className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">1. Cihaz bilgileri</h2>
        <dl className="grid sm:grid-cols-2 gap-x-8 gap-y-2 text-sm">
          {info.map(([k, v]) => <div key={k} className="flex justify-between border-b border-slate-100 py-1"><dt className="text-slate-500">{k}</dt><dd className="font-medium">{v}</dd></div>)}
        </dl>
        {d.notes && <p className="text-sm mt-3"><span className="text-slate-500">Açıklama: </span>{d.notes}</p>}
      </section>

      <section className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">2. Kriterler ve ağırlıklar (AHP)</h2>
        <table className="w-full">
          <thead><tr><th className="th">Kriter</th><th className="th">Tür</th><th className="th">Ağırlık</th></tr></thead>
          <tbody>{r.criteria.map((c) => <tr key={c.name}><td className="td">{c.name}</td><td className="td">{c.benefit ? 'Fayda' : 'Maliyet'}</td><td className="td">%{(c.weight * 100).toFixed(2)}</td></tr>)}</tbody>
        </table>
      </section>

      <section className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">3. AHP sonuçları ve tutarlılık</h2>
        <table className="w-full mb-3">
          <thead><tr><th className="th"></th>{r.criteria.map((c) => <th key={c.name} className="th">{c.name}</th>)}</tr></thead>
          <tbody>{r.ahp.matrix.map((row, i) => <tr key={i}><td className="td font-medium">{r.criteria[i].name}</td>{row.map((v, j) => <td key={j} className="td">{v.toFixed(3)}</td>)}</tr>)}</tbody>
        </table>
        <div className="text-sm flex flex-wrap gap-x-6 gap-y-1">
          <span>λmax: <b>{r.ahp.lambda_max.toFixed(4)}</b></span><span>CI: <b>{r.ahp.ci.toFixed(4)}</b></span>
          <span>RI: <b>{r.ahp.ri}</b></span><span>CR: <b>{r.ahp.cr.toFixed(4)}</b></span>
          {r.ahp.consistent ? <Badge tone="green">Tutarlı (CR ≤ 0,10)</Badge> : <Badge tone="red">Tutarsız (CR &gt; 0,10)</Badge>}
        </div>
      </section>

      <section className="card mb-4 overflow-x-auto">
        <h2 className="font-semibold text-navy-800 mb-3">4. TOPSIS alternatif puanları ve sıralama</h2>
        <table className="w-full">
          <thead><tr><th className="th">Sıra</th><th className="th">Alternatif</th><th className="th">Net kazanç</th><th className="th">Risk/süre</th><th className="th">Çevresel</th><th className="th">Sosyal</th><th className="th">D+</th><th className="th">D−</th><th className="th">Puan</th></tr></thead>
          <tbody>
            {r.ranking.map((x) => (
              <tr key={x.code} className={x.rank === 1 ? 'bg-navy-50' : ''}>
                <td className="td">{x.rank}</td><td className="td font-medium">{x.name}</td><td className="td">{fmtTL(x.values.economic)}</td>
                <td className="td">{x.values.risk.toFixed(1)}</td><td className="td">{x.values.environmental.toFixed(1)}</td><td className="td">{x.values.social.toFixed(1)}</td>
                <td className="td">{x.d_plus.toFixed(4)}</td><td className="td">{x.d_minus.toFixed(4)}</td><td className="td font-semibold">{x.topsis_score.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {r.excluded.length > 0 && (
          <div className="mt-3 text-sm text-slate-600">
            <b>Değerlendirme dışı bırakılanlar:</b>
            <ul className="list-disc pl-5">{r.excluded.map((x) => <li key={x.code}>{x.name}: {x.exclusion_reason}</li>)}</ul>
          </div>
        )}
      </section>

      <section className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">5. Sistem önerisi ve gerekçesi</h2>
        <p className="text-sm mb-3">{r.recommendation}</p>
        <ul className="text-sm space-y-2">{r.ranking.map((x) => <li key={x.code}><b>{x.name}:</b> {x.reason}</li>)}</ul>
      </section>

      <section className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">6. Kullanıcının nihai tercihi</h2>
        {r.final_choice ? (
          <div className="text-sm">
            <p><b>{r.final_choice.name}</b> seçildi ({r.final_choice.decided_at}). {r.agrees_with_system ? 'Karar sistem önerisiyle aynıdır.' : 'Karar sistem önerisinden farklıdır.'}</p>
            {r.final_choice.note && <p className="mt-1 text-slate-600">Not: {r.final_choice.note}</p>}
          </div>
        ) : <p className="text-sm text-slate-500">Kullanıcı henüz nihai kararı onaylamadı.</p>}
      </section>

      <section className="card text-xs text-slate-500">
        <h2 className="font-semibold text-navy-800 text-sm mb-2">Varsayımlar</h2>
        <ul className="list-disc pl-5 space-y-1">{r.assumptions.map((a, i) => <li key={i}>{a}</li>)}</ul>
      </section>
    </div>
  )
}
