import React, { useCallback, useEffect, useState } from 'react'
import { developerAPI } from '../utils/api'
import {
  Activity, AlertTriangle, CheckCircle2, Clock3, Code2, Play, RefreshCw,
  ShieldCheck, Terminal, Wrench, ChevronDown, ChevronUp
} from 'lucide-react'

const Panel = ({ children, className = '' }) => (
  <section className={`rounded-2xl border border-slate-200 bg-white shadow-sm ${className}`}>{children}</section>
)

const pretty = (value) => JSON.stringify(value ?? {}, null, 2)

export default function DeveloperConsole() {
  const [overview, setOverview] = useState(null)
  const [tools, setTools] = useState([])
  const [calls, setCalls] = useState([])
  const [runs, setRuns] = useState([])
  const [selected, setSelected] = useState('')
  const [args, setArgs] = useState('{}')
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [expandedCall, setExpandedCall] = useState(null)
  const [expandedRun, setExpandedRun] = useState(null)

  const load = useCallback(async () => {
    setError('')
    try {
      const [o, t, c, r] = await Promise.all([
        developerAPI.overview(), developerAPI.tools(), developerAPI.calls(), developerAPI.runs()
      ])
      setOverview(o.data)
      setTools(t.data)
      setCalls(c.data)
      setRuns(r.data)
      setSelected(current => current || t.data[0]?.name || '')
    } catch (e) {
      setError(e.response?.data?.detail || 'Unable to load developer telemetry. Check your developer role and MongoDB connection.')
    }
  }, [])

  useEffect(() => { load() }, [load])

  const execute = async () => {
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const parsed = JSON.parse(args || '{}')
      const response = await developerAPI.execute(selected, parsed)
      setResult(response.data)
      await load()
    } catch (e) {
      const message = e.response?.data?.detail || e.message || 'Tool execution failed'
      await load()
      setError(message)
    } finally {
      setBusy(false)
    }
  }

  const activeTool = tools.find(tool => tool.name === selected)
  const stats = [
    { label: 'Registered tools', value: overview?.registered_tools ?? '—', icon: Wrench, tint: 'text-indigo-600 bg-indigo-50' },
    { label: 'Total tool calls', value: overview?.total_calls ?? '—', icon: Activity, tint: 'text-sky-600 bg-sky-50' },
    { label: 'Successful calls', value: overview?.successful_calls ?? '—', icon: CheckCircle2, tint: 'text-emerald-600 bg-emerald-50' },
    { label: 'Failed calls', value: overview?.failed_calls ?? '—', icon: AlertTriangle, tint: 'text-rose-600 bg-rose-50' },
  ]

  return (
    <div className="space-y-7 text-slate-900">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-700">
            <ShieldCheck size={14}/> Restricted developer workspace
          </div>
          <h1 className="text-3xl font-bold tracking-tight">Agent observability</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">
            Inspect the finance tool registry, Copilot CLI activity, orchestrator runs and execution audit trail.
          </p>
        </div>
        <button onClick={load} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold shadow-sm hover:bg-slate-50">
          <RefreshCw size={16}/> Refresh telemetry
        </button>
      </header>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(item => <Panel key={item.label} className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">{item.label}</span>
            <span className={`rounded-xl p-2 ${item.tint}`}><item.icon size={18}/></span>
          </div>
          <div className="mt-3 text-3xl font-bold tracking-tight">{item.value}</div>
        </Panel>)}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.05fr_.95fr]">
        <Panel className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div className="flex items-center gap-2"><Wrench className="text-indigo-600" size={19}/><h2 className="font-semibold">Registered tool catalogue</h2></div>
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-600">{tools.length} tools</span>
          </div>
          <div className="max-h-[490px] space-y-2 overflow-y-auto p-4">
            {tools.map(tool => <button key={tool.name} onClick={() => { setSelected(tool.name); setArgs('{}'); setResult(null) }}
              className={`w-full rounded-xl border p-4 text-left transition ${selected === tool.name ? 'border-indigo-300 bg-indigo-50/70 ring-1 ring-indigo-100' : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50'}`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-sm font-semibold text-slate-800">{tool.name}</span>
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-emerald-700">{tool.risk || 'read'}</span>
              </div>
              <p className="mt-1.5 text-xs leading-5 text-slate-500">{tool.description}</p>
            </button>)}
            {!tools.length && <p className="p-6 text-center text-sm text-slate-500">No tools registered.</p>}
          </div>
        </Panel>

        <Panel className="p-5">
          <div className="mb-4 flex items-center gap-2"><Terminal className="text-indigo-600" size={19}/><h2 className="font-semibold">Tool test bench</h2></div>
          <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">Selected tool</label>
          <select value={selected} onChange={e => { setSelected(e.target.value); setArgs('{}'); setResult(null) }} className="w-full rounded-xl border border-slate-200 bg-white p-3 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100">
            {tools.map(tool => <option key={tool.name} value={tool.name}>{tool.name}</option>)}
          </select>
          <p className="mt-2 min-h-10 text-xs leading-5 text-slate-500">{activeTool?.description || 'Select a registered tool.'}</p>
          <div className="mt-4 flex items-center justify-between"><label className="text-xs font-semibold uppercase tracking-wide text-slate-500">Arguments · JSON</label><button onClick={() => setArgs('{}')} className="text-xs font-medium text-indigo-600">Reset</button></div>
          <textarea value={args} onChange={e => setArgs(e.target.value)} spellCheck="false" rows={7} className="mt-2 w-full rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-5 text-emerald-300 outline-none focus:ring-2 focus:ring-indigo-300"/>
          <button disabled={busy || !selected} onClick={execute} className="mt-3 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50">
            <Play size={15}/>{busy ? 'Executing…' : 'Execute read-only tool'}
          </button>
          {result && <div className="mt-4 overflow-hidden rounded-xl border border-emerald-200">
            <div className="bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800">Execution result</div>
            <pre className="max-h-64 overflow-auto bg-slate-950 p-3 text-xs leading-5 text-emerald-200">{pretty(result)}</pre>
          </div>}
        </Panel>
      </div>

      <Panel className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2"><Code2 size={18} className="text-indigo-600"/><h2 className="font-semibold">Agent run history</h2></div>
          <span className="text-xs text-slate-500">{runs.length} recent runs</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-5 py-3">Run</th><th className="px-5 py-3">Intent</th><th className="px-5 py-3">State</th><th className="px-5 py-3">Steps</th><th className="px-5 py-3">Started</th><th className="px-5 py-3">Inspect</th></tr></thead>
            <tbody>{runs.map(run => <React.Fragment key={run.run_id}>
              <tr className="border-t border-slate-100">
                <td className="px-5 py-3 font-mono text-xs">{run.run_id?.slice(0, 12)}</td>
                <td className="px-5 py-3">{run.intent || '—'}</td>
                <td className="px-5 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${run.status === 'completed' ? 'bg-emerald-50 text-emerald-700' : run.status === 'failed' ? 'bg-rose-50 text-rose-700' : 'bg-amber-50 text-amber-700'}`}>{run.status}</span></td>
                <td className="px-5 py-3">{run.steps?.length || 0}</td>
                <td className="px-5 py-3 text-xs text-slate-500">{run.created_at ? new Date(run.created_at).toLocaleString() : '—'}</td>
                <td className="px-5 py-3"><button onClick={() => setExpandedRun(expandedRun === run.run_id ? null : run.run_id)} className="text-xs font-semibold text-indigo-600">{expandedRun === run.run_id ? 'Hide' : 'Details'}</button></td>
              </tr>
              {expandedRun === run.run_id && <tr className="bg-slate-50"><td colSpan="6" className="px-5 py-4">
                <div className="grid gap-4 lg:grid-cols-2">
                  <div><p className="mb-2 text-xs font-semibold uppercase text-slate-500">Original request</p><pre className="whitespace-pre-wrap rounded-lg bg-slate-950 p-3 text-xs text-emerald-200">{pretty(run.input)}</pre><p className="mb-2 mt-3 text-xs font-semibold uppercase text-slate-500">Final response / error</p><pre className="whitespace-pre-wrap rounded-lg bg-slate-950 p-3 text-xs text-sky-200">{run.error || run.response || 'No response recorded'}</pre></div>
                  <div><p className="mb-2 text-xs font-semibold uppercase text-slate-500">Execution steps and state history</p><pre className="max-h-72 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-sky-200">{pretty({ steps: run.steps, state_history: run.state_history })}</pre></div>
                </div>
              </td></tr>}
            </React.Fragment>)}</tbody>
          </table>
          {!runs.length && <p className="p-6 text-center text-sm text-slate-500">No orchestrator runs recorded yet.</p>}
        </div>
      </Panel>

      <Panel className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-2"><Activity size={18} className="text-indigo-600"/><h2 className="font-semibold">Tool execution audit log</h2></div>
          <span className="text-xs text-slate-500">Latest {calls.length} calls</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[850px] text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500"><tr><th className="px-5 py-3">Tool</th><th className="px-5 py-3">Actor</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Duration</th><th className="px-5 py-3">Timestamp</th><th className="px-5 py-3">Inspect</th></tr></thead>
            <tbody>{calls.map(call => <React.Fragment key={call.id}>
              <tr className="border-t border-slate-100">
                <td className="px-5 py-3 font-mono text-xs">{call.tool_name}</td>
                <td className="px-5 py-3 text-xs text-slate-500">{call.actor}</td>
                <td className="px-5 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${call.status === 'success' ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>{call.status}</span></td>
                <td className="px-5 py-3 text-xs">{call.duration_ms ?? '—'} ms</td>
                <td className="px-5 py-3 text-xs text-slate-500">{call.created_at ? new Date(call.created_at).toLocaleString() : '—'}</td>
                <td className="px-5 py-3"><button onClick={() => setExpandedCall(expandedCall === call.id ? null : call.id)} className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600">{expandedCall === call.id ? <ChevronUp size={14}/> : <ChevronDown size={14}/>}Details</button></td>
              </tr>
              {expandedCall === call.id && <tr className="bg-slate-50"><td colSpan="6" className="px-5 py-4">
                <div className="grid gap-4 lg:grid-cols-2">
                  <div><p className="mb-2 text-xs font-semibold uppercase text-slate-500">Input</p><pre className="max-h-56 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-emerald-200">{pretty(call.input)}</pre></div>
                  <div><p className="mb-2 text-xs font-semibold uppercase text-slate-500">Result / Error</p><pre className="max-h-56 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-sky-200">{pretty(call.error ? { error: call.error } : call.result)}</pre></div>
                </div>
              </td></tr>}
            </React.Fragment>)}</tbody>
          </table>
          {!calls.length && <p className="p-6 text-center text-sm text-slate-500">No tool calls recorded yet.</p>}
        </div>
      </Panel>
      <p className="flex items-center gap-2 text-xs text-slate-400"><Clock3 size={14}/> Telemetry is stored in MongoDB. Refresh to retrieve the latest persisted records.</p>
    </div>
  )
}
