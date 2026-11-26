import React, { useEffect, useState } from 'react'
import { aiAPI } from '../utils/api'
import { Cpu, RefreshCw, Save, CheckCircle2, AlertCircle, Server, ShieldCheck } from 'lucide-react'

export default function Settings() {
  const [model, setModel] = useState('llama3.1:8b')
  const [provider, setProvider] = useState('ollama')
  const [models, setModels] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [notice, setNotice] = useState(null)

  useEffect(() => {
    aiAPI.getSettings()
      .then(({ data }) => { setProvider(data.provider || 'ollama'); setModel(data.model || 'llama3.1:8b') })
      .catch(() => setNotice({ type: 'error', text: 'Could not load saved settings.' }))
      .finally(() => setLoading(false))
  }, [])

  const save = async () => {
    setSaving(true); setNotice(null)
    try {
      await aiAPI.updateSettings({ provider: 'ollama', model: model.trim() })
      setProvider('ollama')
      setNotice({ type: 'success', text: 'Local model settings saved.' })
    } catch (e) {
      setNotice({ type: 'error', text: e.response?.data?.detail || 'Could not save settings.' })
    } finally { setSaving(false) }
  }

  const test = async () => {
    setTesting(true); setNotice(null)
    try {
      const { data } = await aiAPI.testConnection()
      if (data.success) {
        setModels(data.models || [])
        setNotice({ type: 'success', text: `Ollama is reachable. ${data.models?.length || 0} model(s) detected.` })
      } else {
        setNotice({ type: 'error', text: `Ollama connection failed: ${data.message || 'Check that Ollama is running.'}` })
      }
    } catch (e) {
      setNotice({ type: 'error', text: e.response?.data?.detail || 'Could not test the Ollama connection.' })
    } finally { setTesting(false) }
  }

  if (loading) return <div className="p-12 text-center text-sm text-slate-500">Loading settings…</div>

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <header><h1 className="text-3xl font-bold tracking-tight text-slate-900">Settings</h1><p className="mt-1 text-sm text-slate-500">Configure the local reasoning service used by optional AI features.</p></header>
      {notice && <div className={`flex items-start gap-2 rounded-xl border p-4 text-sm ${notice.type === 'success' ? 'border-emerald-200 bg-emerald-50 text-emerald-800' : 'border-rose-200 bg-rose-50 text-rose-700'}`}>{notice.type === 'success' ? <CheckCircle2 size={17}/> : <AlertCircle size={17}/>}<span>{notice.text}</span></div>}

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-5 flex items-center gap-3"><div className="rounded-xl bg-indigo-50 p-3 text-indigo-600"><Cpu size={21}/></div><div><h2 className="font-semibold text-slate-900">Local Ollama connection</h2><p className="text-xs text-slate-500">No cloud API key is required for this setup.</p></div></div>
        <div className="mb-4 flex items-center gap-2 rounded-xl bg-slate-50 p-3 text-xs text-slate-600"><Server size={15}/> Endpoint: http://localhost:11434</div>
        <label className="mb-2 block text-sm font-medium text-slate-700">Model name</label>
        <input value={model} onChange={e => setModel(e.target.value)} list="ollama-models" placeholder="llama3.1:8b" className="w-full rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"/>
        <datalist id="ollama-models">{models.map(name => <option key={name} value={name}/>)}</datalist>
        {models.length > 0 && <p className="mt-2 text-xs text-slate-500">Installed models: {models.join(', ')}</p>}
        <div className="mt-5 flex flex-wrap gap-2">
          <button onClick={test} disabled={testing} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"><RefreshCw size={15} className={testing ? 'animate-spin' : ''}/>{testing ? 'Testing…' : 'Test connection'}</button>
          <button onClick={save} disabled={saving || !model.trim()} className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"><Save size={15}/>{saving ? 'Saving…' : 'Save model'}</button>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-start gap-3"><ShieldCheck className="mt-0.5 text-emerald-600" size={20}/><div><h2 className="font-semibold text-slate-900">GitHub Copilot CLI agent</h2><p className="mt-1 text-sm leading-6 text-slate-500">Developer agent access is configured separately through the project's MCP server. A developer account must be allow-listed in the backend environment. Open the Developer Console for tool registry and execution telemetry.</p></div></div>
      </section>
    </div>
  )
}
