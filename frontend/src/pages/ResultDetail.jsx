import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, fmtTL } from '../api'
import { Badge, ErrorBox, Loading, PageHeader, WarnBox } from '../components/ui.jsx'

export default function ResultDetail() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [choice, setChoice] = useState('')
  const [note, setNote] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    api.analysis(id).then((d) => {
      setData(d)
      setChoice(d.decision?.chosen || d.result.recommended)
      setNote(d.decision?.note || '')
    }).catch(setError)
  }, [id])

  const confirm = async () => {
    setError(null); setSaved(false)
    try { setData(await api.decide(id, choice, note)); setSaved(true) } catch (e) { setError(e) }
  }

  if (!data) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  const { result: r, device: d } = data
  const best = r.ranking[0]
  const chartScore = r.ranking.map((x) => ({ name: x.name, score: +x.topsis_score.toFixed(3), code: x.code }))
  const chartEco = r.ranking.map((x) => ({ name: x.name, kazanc: Math.round(x.values.economic) }))

  return (
    <div>
      <PageHeader title={`Analiz Sonucu: ${d.name}`} subtitle={`${d.brand_model} • ${data.created_at}`}>
        <Link to={`/results/${id}/report`} className="btn-secondary">Raporu Görüntüle</Link>
        <Link to="/analysis" className="btn-primary">Yeni Analiz</Link>
      </PageHeader>
      <ErrorBox error={error} />
      {r.ahp.warning && <WarnBox>{r.ahp.warning}</WarnBox>}

      <div className="rounded-xl bg-navy-800 text-white p-6 mb-4">
        <div className="text-xs uppercase tracking-wide text-navy-200">En uygun alternatif</div>
        <div className="text-3xl font-semibold mt-1">{best.name}</div>
        <div className="mt-1 text-navy-100">TOPSIS puanı {best.topsis_score.toFixed(3)} • Tahmini net kazanç {fmtTL(best.values.economic)}</div>
        <p className="mt-3 text-sm text-navy-100">{r.recommendation}</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2 mb-4">
        <div className="card">
          <h2 className="font-semibold text-navy-800 mb-2">TOPSIS puanları</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chartScore} layout="vertical" margin={{ left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" domain={[0, 1]} />
              <YAxis type="category" dataKey="name" width={130} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="score" name="Puan" radius={[0, 4, 4, 0]}>
                {chartScore.map((e, i) => <Cell key={e.code} fill={i === 0 ? '#0b1736' : '#6b8bc9'} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h2 className="font-semibold text-navy-800 mb-2">Ekonomik kazanç karşılaştırması (TL)</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chartEco}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 10 }} interval={0} />
              <YAxis />
              <Tooltip formatter={(v) => fmtTL(v)} />
              <Bar dataKey="kazanc" name="Net kazanç" fill="#1f3a78" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card mb-4">
        <h2 className="font-semibold text-navy-800 mb-3">Alternatif sıralaması ve gerekçeler</h2>
        <div className="space-y-3">
          {r.ranking.map((x) => (
            <div key={x.code} className={`rounded-lg border p-4 ${x.rank === 1 ? 'border-navy-600 bg-navy-50' : 'border-slate-200'}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-semibold text-navy-800">{x.rank}. {x.name}</div>
                <div className="flex gap-2"><Badge tone="navy">Puan {x.topsis_score.toFixed(3)}</Badge><Badge tone={x.values.economic > 0 ? 'green' : 'gray'}>{fmtTL(x.values.economic)}</Badge></div>
              </div>
              <p className="text-sm text-slate-600 mt-2">{x.reason}</p>
            </div>
          ))}
          {r.excluded.map((x) => (
            <div key={x.code} className="rounded-lg border border-dashed border-slate-300 p-4 bg-slate-50">
              <div className="font-medium text-slate-500">{x.name} <Badge tone="red">Değerlendirme dışı</Badge></div>
              <p className="text-sm text-slate-500 mt-1">{x.exclusion_reason}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3 mb-4">
        {r.ranking.slice(0, 3).map((x) => (
          <div key={x.code} className="card">
            <h3 className="font-semibold text-navy-800 mb-2">{x.rank}. {x.name}</h3>
            <div className="text-xs font-semibold text-emerald-700 mb-1">AVANTAJLAR</div>
            <ul className="list-disc pl-5 text-sm space-y-1 mb-3">{x.pros.length ? x.pros.map((p, i) => <li key={i}>{p}</li>) : <li>Belirgin bir avantaj yok.</li>}</ul>
            <div className="text-xs font-semibold text-red-700 mb-1">DEZAVANTAJLAR</div>
            <ul className="list-disc pl-5 text-sm space-y-1">{x.cons.length ? x.cons.map((p, i) => <li key={i}>{p}</li>) : <li>Belirgin bir dezavantaj yok.</li>}</ul>
          </div>
        ))}
      </div>

      <div className="card mb-4 overflow-x-auto">
        <h2 className="font-semibold text-navy-800 mb-3">Kriter ağırlıkları ve karar matrisi</h2>
        <table className="w-full mb-2">
          <thead><tr><th className="th">Alternatif</th>{r.criteria.map((c, i) => <th key={c.code} className="th">{c.name}<div className="normal-case font-normal">ağırlık %{(r.weights[i] * 100).toFixed(1)} • {c.benefit ? 'fayda' : 'maliyet'}</div></th>)}</tr></thead>
          <tbody>
            {r.ranking.map((x) => (
              <tr key={x.code}><td className="td font-medium">{x.name}</td>{r.criteria.map((c) => <td key={c.code} className="td">{c.code === 'economic' ? fmtTL(x.values[c.code]) : x.values[c.code].toFixed(1)}</td>)}</tr>
            ))}
          </tbody>
        </table>
        <p className="text-xs text-slate-500">AHP tutarlılık oranı CR = {r.ahp.cr.toFixed(4)} ({r.ahp.consistent ? 'tutarlı' : 'tutarsız'}), λmax = {r.ahp.lambda_max.toFixed(4)}.</p>
      </div>

      <div className="card">
        <h2 className="font-semibold text-navy-800 mb-1">Nihai karar</h2>
        <p className="text-sm text-slate-500 mb-3">Sistem yalnızca öneri sunar; kararı siz verirsiniz. Onaylanan karar kaydedilir.</p>
        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <label className="label">Seçilen alternatif</label>
            <select className="input" value={choice} onChange={(e) => { setChoice(e.target.value); setSaved(false) }}>
              {r.ranking.map((x) => <option key={x.code} value={x.code}>{x.rank}. {x.name}{x.rank === 1 ? ' (sistem önerisi)' : ''}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Gerekçe / not (isteğe bağlı)</label>
            <input className="input" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
          </div>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <button className="btn-primary" onClick={confirm}>Kararı Onayla</button>
          {data.decision && <Badge tone="green">Onaylandı: {r.ranking.find((x) => x.code === data.decision.chosen)?.name} ({data.decision.created_at})</Badge>}
          {saved && <span className="text-sm text-emerald-700">Karar veritabanına kaydedildi.</span>}
        </div>
      </div>
    </div>
  )
}
