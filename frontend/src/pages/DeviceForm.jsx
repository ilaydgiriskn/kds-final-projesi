import React, { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { ErrorBox, Loading, PageHeader } from '../components/ui.jsx'

const EMPTY = {
  name: '', device_type: 'Laptop', brand_model: '', age: '', cosmetic_condition: 3, hardware_condition: 3,
  fault_status: 'Yok', market_value: '', repair_cost: 0, repair_days: 0, notes: '',
}
const SCALE = { 1: '1 - Çok kötü', 2: '2 - Kötü', 3: '3 - Orta', 4: '4 - İyi', 5: '5 - Çok iyi' }

function Field({ label, error, hint, children }) {
  return (
    <div>
      <label className="label">{label}</label>
      {children}
      {hint && !error && <p className="text-xs text-slate-400 mt-1">{hint}</p>}
      {error && <p className="text-xs text-red-600 mt-1">{error}</p>}
    </div>
  )
}

export default function DeviceForm() {
  const { id } = useParams()
  const nav = useNavigate()
  const [meta, setMeta] = useState(null)
  const [f, setF] = useState(EMPTY)
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    api.meta().then(setMeta).catch(setError)
    if (id) api.device(id).then((d) => setF({ ...EMPTY, ...d })).catch(setError)
    else setF(EMPTY)
  }, [id])

  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError(null); setFields({})
    setSaving(true)
    try {
      if (id) await api.updateDevice(id, f)
      else await api.createDevice(f)
      nav('/devices')
    } catch (err) {
      setError(err); setFields(err.fields || {})
    } finally { setSaving(false) }
  }

  if (!meta) return <>{error ? <ErrorBox error={error} /> : <Loading />}</>
  const err = (k) => fields[k]
  const cls = (k) => `input ${err(k) ? 'border-red-400' : ''}`
  return (
    <div>
      <PageHeader title={id ? 'Cihazı Düzenle' : 'Yeni Cihaz Ekle'} subtitle="Tüm bilgiler manuel girilir; sistem tahmin üretmez." />
      <ErrorBox error={error} />
      <form onSubmit={submit} className="card max-w-4xl" noValidate>
        <div className="grid gap-4 md:grid-cols-2">
          <Field label="Cihaz adı *" error={err('name')}><input className={cls('name')} value={f.name} onChange={set('name')} placeholder="Ör. Ofis laptopu" /></Field>
          <Field label="Cihaz türü *" error={err('device_type')}>
            <select className={cls('device_type')} value={f.device_type} onChange={set('device_type')}>{meta.device_types.map((t) => <option key={t}>{t}</option>)}</select>
          </Field>
          <Field label="Marka ve model *" error={err('brand_model')}><input className={cls('brand_model')} value={f.brand_model} onChange={set('brand_model')} placeholder="Ör. Lenovo ThinkPad T480" /></Field>
          <Field label="Cihazın yaşı (yıl) *" error={err('age')}><input type="number" step="0.5" min="0" className={cls('age')} value={f.age} onChange={set('age')} /></Field>
          <Field label="Kozmetik durum *" error={err('cosmetic_condition')}>
            <select className={cls('cosmetic_condition')} value={f.cosmetic_condition} onChange={set('cosmetic_condition')}>{Object.entries(SCALE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
          </Field>
          <Field label="Donanım durumu *" error={err('hardware_condition')}>
            <select className={cls('hardware_condition')} value={f.hardware_condition} onChange={set('hardware_condition')}>{Object.entries(SCALE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
          </Field>
          <Field label="Arıza durumu *" error={err('fault_status')} hint="Şişmiş batarya, sıvı teması gibi tehlikeler için 'Güvenlik riski' seçin.">
            <select className={cls('fault_status')} value={f.fault_status} onChange={set('fault_status')}>{meta.fault_levels.map((t) => <option key={t}>{t}</option>)}</select>
          </Field>
          <Field label="Tahmini ikinci el piyasa değeri (TL) *" error={err('market_value')} hint="Cihazın sorunsuz çalışır haldeki değeri.">
            <input type="number" min="0" className={cls('market_value')} value={f.market_value} onChange={set('market_value')} />
          </Field>
          <Field label="Tahmini tamir maliyeti (TL) *" error={err('repair_cost')}><input type="number" min="0" className={cls('repair_cost')} value={f.repair_cost} onChange={set('repair_cost')} /></Field>
          <Field label="Tahmini tamir süresi (gün) *" error={err('repair_days')}><input type="number" min="0" step="1" className={cls('repair_days')} value={f.repair_days} onChange={set('repair_days')} /></Field>
        </div>
        <div className="mt-4">
          <Field label="Ek açıklama" error={err('notes')}><textarea rows={3} className={cls('notes')} value={f.notes} onChange={set('notes')} /></Field>
        </div>
        <div className="flex gap-2 mt-6">
          <button className="btn-primary" disabled={saving}>{saving ? 'Kaydediliyor…' : 'Kaydet'}</button>
          <button type="button" className="btn-secondary" onClick={() => nav('/devices')}>İptal</button>
        </div>
      </form>
    </div>
  )
}
