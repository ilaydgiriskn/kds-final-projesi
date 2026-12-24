import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import { api, ALT_NAMES, fmtTL } from '../api'
import { Badge, ErrorBox, Loading, PageHeader, Stat } from '../components/ui.jsx'

const COLORS = ['#0b1736', '#2f4f93', '#6b8bc9', '#a9bde3', '#94a3b8']

export default function Dashboard() {
  const [d, setD] = useState(null)
  const [error, setError] = useState(null)
  useEffect(() => { api.dashboard().then(setD).catch(setError) }, [])
  if (error) return <ErrorBox error={error} />
  if (!d) return <Loading />
  const chart = d.distribution.filter((x) => x.value > 0)
  return (
    <div>
      <PageHeader title="Dashboard" subtitle="Cihaz değerlendirme kararlarının genel görünümü">
        <Link to="/devices/new" className="btn-primary">+ Yeni Cihaz</Link>
      </PageHeader>
      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4 mb-6">
        <Stat label="Kayıtlı cihaz" value={d.total_devices} />
        <Stat label="Analiz edilen" value={d.analyzed_devices} hint={`${d.decided_devices} cihazda karar onaylandı`} />
        <Stat label="Satışa uygun" value={d.sale_devices} hint="Direkt, tamir veya parça satışı" />
        <Stat label="Bağışa uygun" value={d.donation_devices} />
        <Stat label="Geri dönüşüme yönlendirilen" value={d.recycling_devices} />
        <Stat label="Toplam tahmini değer" value={fmtTL(d.total_value)} hint="Kayıtlı cihazların piyasa değeri" />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="font-semibold text-navy-800 mb-3">Karar dağılımı</h2>
          {chart.length === 0 ? <p className="text-sm text-slate-500 py-10 text-center">Henüz analiz yapılmadı.</p> : (
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie data={chart} dataKey="value" nameKey="name" outerRadius={90} label={(e) => e.value}>
                  {chart.map((e, i) => <Cell key={e.code} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip /><Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
        <div className="card">
          <h2 className="font-semibold text-navy-800 mb-3">Alternatiflere göre cihaz sayısı</h2>
          {chart.length === 0 ? <p className="text-sm text-slate-500 py-10 text-center">Henüz analiz yapılmadı.</p> : (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={d.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" name="Cihaz" fill="#1f3a78" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
      <div className="card mt-4 overflow-x-auto">
        <h2 className="font-semibold text-navy-800 mb-3">Son analizler</h2>
        {d.recent.length === 0 ? <p className="text-sm text-slate-500">Henüz analiz yok.</p> : (
          <table className="w-full">
            <thead><tr><th className="th">Cihaz</th><th className="th">Tarih</th><th className="th">Sistem önerisi</th><th className="th">Kullanıcı kararı</th><th className="th"></th></tr></thead>
            <tbody>
              {d.recent.map((r) => (
                <tr key={r.id}>
                  <td className="td font-medium">{r.device_name}</td>
                  <td className="td">{r.created_at}</td>
                  <td className="td"><Badge tone="navy">{ALT_NAMES[r.recommended]}</Badge></td>
                  <td className="td">{r.chosen ? <Badge tone="green">{ALT_NAMES[r.chosen]}</Badge> : <Badge>Bekliyor</Badge>}</td>
                  <td className="td"><Link className="text-navy-600 hover:underline" to={`/results/${r.id}`}>Görüntüle</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
