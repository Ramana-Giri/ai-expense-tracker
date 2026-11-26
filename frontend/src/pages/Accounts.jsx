import React, { useEffect, useState } from 'react'
import { Plus, Trash2, Pencil, CreditCard, X, Check, Loader2 } from 'lucide-react'
import { paymentMethodAPI } from '../utils/api'

export default function Accounts() {
  const [methods, setMethods] = useState([])
  const [newMethod, setNewMethod] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editingValue, setEditingValue] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    try {
      const response = await paymentMethodAPI.getAll()
      setMethods(response.data)
      setError('')
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not load payment methods')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const add = async (e) => {
    e.preventDefault()
    if (!newMethod.trim()) return
    setSaving(true)
    setError('')
    try {
      await paymentMethodAPI.create({ name: newMethod.trim() })
      setNewMethod('')
      await load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not add payment method')
    } finally {
      setSaving(false)
    }
  }

  const save = async (id) => {
    if (!editingValue.trim()) return
    setSaving(true)
    setError('')
    try {
      await paymentMethodAPI.update(id, { name: editingValue.trim() })
      setEditingId(null)
      setEditingValue('')
      await load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not update payment method')
    } finally {
      setSaving(false)
    }
  }

  const remove = async (id) => {
    if (!window.confirm('Delete this custom payment method?')) return
    setError('')
    try {
      await paymentMethodAPI.delete(id)
      await load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not delete payment method')
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <header>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Accounts & payment methods</h1>
        <p className="mt-1 text-sm text-slate-500">Manage the payment methods available when recording transactions. Your custom methods are stored in MongoDB.</p>
      </header>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      <form onSubmit={add} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <label className="mb-2 block text-sm font-semibold text-slate-700">Add a payment method</label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input value={newMethod} onChange={e => setNewMethod(e.target.value)} maxLength={60} placeholder="e.g. Amazon Pay, Wallet" className="min-w-0 flex-1 rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"/>
          <button disabled={saving || !newMethod.trim()} className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"><Plus size={17}/>{saving ? 'Saving…' : 'Add method'}</button>
        </div>
      </form>

      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div><h2 className="font-semibold text-slate-900">Available payment methods</h2><p className="mt-0.5 text-xs text-slate-500">Default methods are protected; custom methods can be edited or removed.</p></div>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">{methods.length} methods</span>
        </div>
        {loading ? <div className="flex items-center justify-center gap-2 p-12 text-sm text-slate-500"><Loader2 className="animate-spin" size={17}/> Loading methods…</div> : (
          <div className="divide-y divide-slate-100">
            {methods.map(method => <div key={method.id ?? `default-${method.name}`} className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
              <div className="flex min-w-0 items-center gap-3">
                <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600"><CreditCard size={18}/></div>
                <div className="min-w-0">
                  {editingId === method.id ? <input value={editingValue} onChange={e => setEditingValue(e.target.value)} maxLength={60} className="rounded-lg border border-slate-300 px-2 py-1 text-sm outline-none focus:border-indigo-400"/> : <p className="truncate text-sm font-semibold text-slate-800">{method.name}</p>}
                  <p className="mt-0.5 text-xs text-slate-400">{method.is_default ? 'Built-in' : 'Saved to your account'}</p>
                </div>
              </div>
              {!method.is_default && <div className="flex items-center gap-1">
                {editingId === method.id ? <>
                  <button disabled={saving} onClick={() => save(method.id)} className="rounded-lg p-2 text-emerald-600 hover:bg-emerald-50" title="Save"><Check size={17}/></button>
                  <button onClick={() => setEditingId(null)} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100" title="Cancel"><X size={17}/></button>
                </> : <>
                  <button onClick={() => { setEditingId(method.id); setEditingValue(method.name) }} className="rounded-lg p-2 text-indigo-600 hover:bg-indigo-50" title="Edit"><Pencil size={16}/></button>
                  <button onClick={() => remove(method.id)} className="rounded-lg p-2 text-rose-600 hover:bg-rose-50" title="Delete"><Trash2 size={16}/></button>
                </>}
              </div>}
            </div>)}
            {!methods.length && <p className="p-10 text-center text-sm text-slate-500">No payment methods configured.</p>}
          </div>
        )}
      </section>
    </div>
  )
}
