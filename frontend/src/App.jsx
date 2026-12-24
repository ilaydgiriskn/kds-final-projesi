import React, { useState } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import Dashboard from './pages/Dashboard.jsx'
import Devices from './pages/Devices.jsx'
import DeviceForm from './pages/DeviceForm.jsx'
import Analysis from './pages/Analysis.jsx'
import Results from './pages/Results.jsx'
import ResultDetail from './pages/ResultDetail.jsx'
import Report from './pages/Report.jsx'

const NAV = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/devices', label: 'Cihazlarım' },
  { to: '/devices/new', label: 'Yeni Cihaz Ekle' },
  { to: '/analysis', label: 'Karar Analizi' },
  { to: '/results', label: 'Sonuçlar ve Raporlar' },
]

export default function App() {
  const [open, setOpen] = useState(false)
  return (
    <div className="min-h-screen md:flex">
      <header className="md:hidden bg-navy-900 text-white px-4 py-3 flex items-center justify-between no-print">
        <span className="font-semibold">Cihaz KDS</span>
        <button className="btn bg-navy-700 text-white" onClick={() => setOpen(!open)}>Menü</button>
      </header>
      <aside className={`${open ? 'block' : 'hidden'} md:block md:w-64 md:min-h-screen bg-navy-900 text-white shrink-0`}>
        <div className="hidden md:block px-6 py-6 border-b border-navy-700">
          <div className="text-lg font-semibold">Cihaz KDS</div>
          <div className="text-xs text-navy-200 mt-1">İkinci El / Kullanım Ömrü Dolan Elektronik Cihaz Değerlendirme</div>
        </div>
        <nav className="p-3 space-y-1">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `block rounded-lg px-4 py-2.5 text-sm ${isActive ? 'bg-white text-navy-800 font-medium' : 'text-navy-100 hover:bg-navy-700'}`}>
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden md:block px-6 py-4 text-xs text-navy-200">AHP + TOPSIS ile çok kriterli karar desteği</div>
      </aside>
      <main className="flex-1 p-4 md:p-8 min-w-0">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/devices" element={<Devices />} />
          <Route path="/devices/new" element={<DeviceForm />} />
          <Route path="/devices/:id/edit" element={<DeviceForm />} />
          <Route path="/analysis" element={<Analysis />} />
          <Route path="/results" element={<Results />} />
          <Route path="/results/:id" element={<ResultDetail />} />
          <Route path="/results/:id/report" element={<Report />} />
          <Route path="*" element={<div className="card">Sayfa bulunamadı.</div>} />
        </Routes>
      </main>
    </div>
  )
}
