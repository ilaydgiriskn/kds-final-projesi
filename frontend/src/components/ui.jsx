import React from 'react'

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 mb-6">
      <div>
        <h1 className="text-2xl font-semibold text-navy-800">{title}</h1>
        {subtitle && <p className="text-sm text-slate-500 mt-1">{subtitle}</p>}
      </div>
      <div className="flex gap-2 no-print">{children}</div>
    </div>
  )
}

export function Loading() {
  return <div className="text-slate-500 text-sm py-10 text-center">Yükleniyor…</div>
}

export function ErrorBox({ error }) {
  if (!error) return null
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 text-red-800 text-sm px-4 py-3 mb-4">
      {error.message || String(error)}
    </div>
  )
}

export function WarnBox({ children }) {
  return <div className="rounded-lg border border-amber-300 bg-amber-50 text-amber-900 text-sm px-4 py-3 mb-4">{children}</div>
}

const TONES = {
  navy: 'bg-navy-100 text-navy-800',
  green: 'bg-emerald-100 text-emerald-800',
  amber: 'bg-amber-100 text-amber-800',
  red: 'bg-red-100 text-red-800',
  gray: 'bg-slate-100 text-slate-700',
}

export function Badge({ tone = 'gray', children }) {
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${TONES[tone]}`}>{children}</span>
}

export function statusTone(status) {
  return status === 'Karar verildi' ? 'green' : status === 'Analiz edildi' ? 'navy' : 'gray'
}

export function faultTone(f) {
  return f === 'Yok' ? 'green' : f === 'Hafif' || f === 'Orta' ? 'amber' : 'red'
}

export function Stat({ label, value, hint }) {
  return (
    <div className="card">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="text-2xl font-semibold text-navy-800 mt-1">{value}</div>
      {hint && <div className="text-xs text-slate-400 mt-1">{hint}</div>}
    </div>
  )
}
