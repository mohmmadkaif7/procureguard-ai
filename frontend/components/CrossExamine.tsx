'use client'

import { FormEvent, useEffect, useRef, useState } from 'react'
import { Loader2, MessageSquare, Send } from 'lucide-react'
import { AnalysisResult, API_URL, ProcurementCase, readResponse } from './procurement'

export default function CrossExamine({ caseData, results }: {
  caseData: ProcurementCase
  results: AnalysisResult
}) {
  const [messages, setMessages] = useState<{ question: string; answer: string }[]>([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)

  useEffect(() => () => request.current?.abort(), [])

  async function ask(event: FormEvent) {
    event.preventDefault()
    if (!question.trim() || request.current) return
    const controller = new AbortController()
    request.current = controller
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_URL}/ask_bench`, {
        method: 'POST',
        signal: controller.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ case_data: caseData, verdict_data: results, question: question.trim() }),
      })
      const { answer } = await readResponse<{ answer: string }>(response)
      setMessages(previous => [...previous, { question: question.trim(), answer }])
      setQuestion('')
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error instanceof TypeError ? 'Cannot reach the backend. Check that it is running and try again.' : String((error as Error).message))
      }
    } finally {
      if (!controller.signal.aborted) setLoading(false)
      request.current = null
    }
  }

  return (
    <section className="panel p-5 print:hidden">
      <h2 className="flex items-center gap-2 text-lg font-semibold"><MessageSquare className="h-5 w-5 text-teal-700" aria-hidden="true" /> Ask about this assessment</h2>
      <div aria-live="polite" className="space-y-3">
        {messages.map((message, index) => (
          <div key={index} className="mt-4 rounded-lg bg-slate-50 p-4 text-sm leading-relaxed">
            <p className="font-semibold">{message.question}</p>
            <p className="mt-2 whitespace-pre-wrap">{message.answer}</p>
          </div>
        ))}
        {loading && <p className="mt-3 flex items-center gap-2 text-sm text-slate-600"><Loader2 className="h-4 w-4 animate-spin" /> Waiting for Ollama…</p>}
      </div>
      {error && <p role="alert" className="mt-3 text-sm text-rose-700">{error}</p>}
      <form onSubmit={ask} className="mt-4 flex flex-wrap gap-2">
        <label htmlFor="follow-up" className="sr-only">Question about the assessment</label>
        <input id="follow-up" className="field min-w-0 flex-1" value={question} onChange={event => setQuestion(event.target.value)} maxLength={1000} placeholder="What should the reviewer verify?" disabled={loading} required />
        <button className="button-primary" type="submit" disabled={loading || !question.trim()}><Send className="h-4 w-4" aria-hidden="true" /> Ask</button>
      </form>
    </section>
  )
}
