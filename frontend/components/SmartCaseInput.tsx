'use client'

import { FormEvent, useEffect, useRef, useState } from 'react'
import { Loader2 } from 'lucide-react'
import { API_URL, ProcurementCase, readResponse } from './procurement'

export default function SmartCaseInput({ onParsed }: { onParsed: (data: ProcurementCase) => void }) {
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])

  async function extract(event: FormEvent) {
    event.preventDefault()
    if (!text.trim() || request.current) return
    const controller = new AbortController()
    request.current = controller
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_URL}/parse_tender`, {
        method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }),
      })
      onParsed(await readResponse<ProcurementCase>(response))
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof TypeError
        ? 'Cannot reach the backend. Try again or use the manual form.' : (error as Error).message)
    } finally {
      request.current = null
      if (!controller.signal.aborted) setLoading(false)
    }
  }

  return (
    <form className="space-y-3" onSubmit={extract}>
      <label htmlFor="tender-text" className="block text-sm font-medium">Tender notice text</label>
      <textarea id="tender-text" className="field" rows={8} maxLength={8000} value={text} onChange={event => setText(event.target.value)} required disabled={loading} />
      <p className="text-sm text-slate-600">Check the extracted details against the original notice before reviewing the case.</p>
      {error && <p role="alert" className="error-message">{error}</p>}
      <button className="button-primary" type="submit" disabled={loading || !text.trim()}>
        {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
        {loading ? 'Extracting case details…' : 'Extract case details'}
      </button>
    </form>
  )
}
