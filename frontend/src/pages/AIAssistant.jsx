import React, { useRef, useState } from 'react'
import { aiAPI } from '../utils/api'
import { Bot, Send, Sparkles, User, Loader2, CheckCircle2, AlertCircle, Wrench } from 'lucide-react'

const suggestions = [
  'How much did I spend this month?',
  'Show my spending by category',
  'Find duplicate transactions',
  'Search for Swiggy transactions',
]

function money(paise) {
  return `₹${(Number(paise || 0) / 100).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export default function AIAssistant() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hi! I can analyse the transactions you have recorded, summarise your cash flow, break down spending and identify possible duplicates. I only use your saved data and won’t change or delete transactions.' }
  ])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  const send = async (text = input) => {
    const message = text.trim()
    if (!message || busy) return
    setInput('')
    setError('')
    setMessages(current => [...current, { role: 'user', content: message }])
    setBusy(true)
    try {
      const response = await aiAPI.chat(message)
      setMessages(current => [...current, {
        role: 'assistant',
        content: response.data.response,
        execution_steps: response.data.execution_steps || [],
        run_id: response.data.run_id,
        error: response.data.error
      }])
    } catch (e) {
      setError(e.response?.data?.detail || 'The assistant could not process your request. Please try again.')
    } finally {
      setBusy(false)
      setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }), 50)
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100vh-7rem)] max-w-5xl flex-col gap-5">
      <header>
        <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700"><Sparkles size={14}/> Personal finance agent</div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">AI Financial Assistant</h1>
        <p className="mt-1 text-sm text-slate-500">Ask questions about your recorded transactions. The assistant plans and executes read-only finance tools.</p>
      </header>

      <div className="flex-1 rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="flex items-center gap-3"><div className="rounded-xl bg-indigo-600 p-2 text-white"><Bot size={19}/></div><div><p className="font-semibold text-slate-900">Expense Agent</p><p className="text-xs text-emerald-600">Ready · Read-only access</p></div></div>
          <span className="hidden rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500 sm:inline">Private to your account</span>
        </div>

        <div className="max-h-[55vh] min-h-[360px] space-y-5 overflow-y-auto p-5">
          {messages.map((message, index) => <div key={index} className={`flex gap-3 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${message.role === 'user' ? 'bg-slate-100 text-slate-600' : 'bg-indigo-50 text-indigo-700'}`}>
              {message.role === 'user' ? <User size={17}/> : <Bot size={18}/>}
            </div>
            <div className={`max-w-[85%] space-y-3 ${message.role === 'user' ? 'text-right' : ''}`}>
              <div className={`inline-block rounded-2xl px-4 py-3 text-left text-sm leading-6 ${message.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-slate-50 text-slate-800'}`}>{message.content}</div>
              {message.execution_steps?.length > 0 && <div className="rounded-xl border border-slate-200 bg-white p-3 text-left">
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500"><Wrench size={13}/> Actions performed</div>
                {message.execution_steps.map((step, i) => <div key={i} className="flex items-start gap-2 py-1.5 text-xs text-slate-600">
                  <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-emerald-600"/><span>{step.step}</span>
                </div>)}
                {message.run_id && <p className="mt-2 border-t border-slate-100 pt-2 font-mono text-[10px] text-slate-400">Run {message.run_id}</p>}
              </div>}
            </div>
          </div>)}
          {busy && <div className="flex items-center gap-3 text-sm text-slate-500"><div className="rounded-xl bg-indigo-50 p-2 text-indigo-600"><Bot size={17}/></div><Loader2 size={15} className="animate-spin"/> Planning and running finance tools…</div>}
          <div ref={bottomRef}/>
        </div>

        <div className="border-t border-slate-100 p-4">
          {error && <div className="mb-3 flex items-center gap-2 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700"><AlertCircle size={14}/>{error}</div>}
          <div className="mb-3 flex flex-wrap gap-2">{suggestions.map(item => <button key={item} disabled={busy} onClick={() => send(item)} className="rounded-full border border-slate-200 px-3 py-1.5 text-xs text-slate-600 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50">{item}</button>)}</div>
          <form onSubmit={e => { e.preventDefault(); send() }} className="flex items-end gap-2">
            <textarea value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }} rows={2} maxLength={1000} placeholder="Ask about your spending, income or transactions…" className="min-h-[48px] flex-1 resize-none rounded-xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100"/>
            <button disabled={busy || !input.trim()} className="inline-flex h-12 items-center gap-2 rounded-xl bg-indigo-600 px-4 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-40"><Send size={16}/><span className="hidden sm:inline">Send</span></button>
          </form>
          <p className="mt-2 text-[11px] text-slate-400">The agent does not create, edit or delete transactions. Figures are calculated from your imported and manually entered records.</p>
        </div>
      </div>
    </div>
  )
}
