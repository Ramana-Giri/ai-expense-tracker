import React, { useEffect, useState } from 'react'
import { statementAPI } from '../utils/api'
import { UploadCloud, FileText, CheckCircle2, AlertCircle, Loader2, RefreshCw } from 'lucide-react'

export default function Statements() {
  const [file, setFile] = useState(null)
  const [job, setJob] = useState(null)
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadHistory = async () => {
    try { const r = await statementAPI.history(); setHistory(r.data) } catch (e) { console.error(e) }
  }
  useEffect(() => { loadHistory() }, [])
  useEffect(() => {
    if (!job?.job_id || ['completed', 'failed'].includes(job.status)) return
    const timer = setInterval(async () => {
      try {
        const r = await statementAPI.getJob(job.job_id)
        setJob(r.data)
        if (['completed', 'failed'].includes(r.data.status)) { clearInterval(timer); setBusy(false); loadHistory() }
      } catch (e) { setError(e.response?.data?.detail || 'Could not read import status') }
    }, 1500)
    return () => clearInterval(timer)
  }, [job?.job_id, job?.status])

  const upload = async (e) => {
    e.preventDefault(); if (!file) return
    setBusy(true); setError(''); setJob({ status: 'queued', stage: 'Uploading statement', progress: 3 })
    try {
      const data = new FormData(); data.append('file', file)
      const r = await statementAPI.upload(data)
      setJob({ ...r.data, progress: 5, stage: 'Queued for processing' }); setFile(null); e.target.reset()
    } catch (err) { setBusy(false); setJob(null); setError(err.response?.data?.detail || 'Statement upload failed') }
  }

  return <div className="space-y-6">
    <div><h1 className="text-3xl font-bold text-gray-900">Import Bank Statement</h1><p className="text-gray-600 mt-1">Upload PDF, CSV or Excel statements. The importer extracts transactions, checks duplicates and updates your dashboard.</p></div>
    <form onSubmit={upload} className="bg-white rounded-xl shadow p-6 space-y-4">
      <div className="border-2 border-dashed border-blue-200 rounded-xl p-8 text-center bg-blue-50/40">
        <UploadCloud className="mx-auto text-blue-600" size={38}/><h2 className="font-semibold text-lg mt-3">Choose your bank statement</h2>
        <p className="text-sm text-gray-500 mt-1">PDF, CSV, XLSX or XLSM · Maximum 20 MB</p>
        <input className="mt-5 block mx-auto text-sm" type="file" accept=".pdf,.csv,.xlsx,.xlsm" onChange={e => setFile(e.target.files?.[0] || null)} />
        {file && <p className="text-sm text-blue-700 mt-3">Selected: {file.name}</p>}
      </div>
      <div className="flex flex-wrap gap-3 items-center"><button disabled={!file || busy} className="px-5 py-2.5 rounded-lg bg-blue-600 text-white font-semibold disabled:opacity-50">{busy ? 'Processing…' : 'Upload and import transactions'}</button><span className="text-xs text-gray-500">Scanned PDFs use Tesseract OCR when available.</span></div>
      {error && <div className="rounded-lg bg-red-50 text-red-700 p-3 text-sm flex gap-2"><AlertCircle size={18}/>{error}</div>}
    </form>
    {job && <div className="bg-white rounded-xl shadow p-6 space-y-3">
      <div className="flex items-center justify-between"><h2 className="font-semibold">Import progress</h2><span className="text-sm capitalize text-gray-500">{job.status}</span></div>
      <div className="h-2.5 bg-gray-100 rounded-full overflow-hidden"><div className="h-full bg-blue-600 transition-all" style={{ width: `${job.progress || 0}%` }}/></div>
      <div className="flex items-center gap-2 text-sm text-gray-700">{job.status === 'completed' ? <CheckCircle2 className="text-green-600"/> : job.status === 'failed' ? <AlertCircle className="text-red-600"/> : <Loader2 className="animate-spin text-blue-600"/>}{job.stage}</div>
      {job.status === 'completed' && <div className="grid grid-cols-3 gap-3 text-center"><div className="bg-green-50 rounded-lg p-3"><div className="text-2xl font-bold text-green-700">{job.imported || 0}</div><div className="text-xs text-gray-500">Imported</div></div><div className="bg-amber-50 rounded-lg p-3"><div className="text-2xl font-bold text-amber-700">{job.duplicates || 0}</div><div className="text-xs text-gray-500">Duplicates skipped</div></div><div className="bg-gray-50 rounded-lg p-3"><div className="text-2xl font-bold">{job.total_detected || 0}</div><div className="text-xs text-gray-500">Detected</div></div></div>}
      {job.error && <p className="text-sm text-red-700 bg-red-50 rounded-lg p-3">{job.error}</p>}
    </div>}
    <div className="bg-white rounded-xl shadow p-6"><div className="flex items-center justify-between mb-4"><h2 className="font-semibold text-lg">Import history</h2><button onClick={loadHistory} className="text-blue-600 text-sm flex items-center gap-1"><RefreshCw size={14}/> Refresh</button></div>
      {history.length === 0 ? <p className="text-sm text-gray-500">No statements uploaded yet.</p> : <div className="divide-y">{history.map(h => <div key={h.job_id} className="py-3 flex flex-wrap justify-between gap-2"><div className="flex gap-3 items-center"><FileText className="text-gray-400"/><div><div className="font-medium text-sm">{h.filename}</div><div className="text-xs text-gray-500">{h.created_at ? new Date(h.created_at).toLocaleString() : ''} · {h.parser || 'Awaiting parser'}</div></div></div><div className="text-right text-sm"><span className={h.status === 'completed' ? 'text-green-700' : h.status === 'failed' ? 'text-red-700' : 'text-blue-700'}>{h.status}</span><div className="text-xs text-gray-500">{h.imported ?? 0} imported · {h.duplicates ?? 0} duplicates</div></div></div>)}</div>}
    </div>
  </div>
}
