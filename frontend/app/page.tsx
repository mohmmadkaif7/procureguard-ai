'use client'

import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, FileCheck2, FilePlus2, FileText, Loader2, ShieldCheck } from 'lucide-react'
import AssessmentReport from '@/components/AssessmentReport'
import CaseInputForm from '@/components/CaseInputForm'
import LiveDebate from '@/components/LiveDebate'
import {
  AGENTS, Agent, AgentState, AnalysisEvent, AnalysisResult, API_URL, METHODS, ProcurementCase,
  PROJECT_TITLE, readResponse, TAGLINE,
} from '@/components/procurement'

const samples = [
  { id: 'compliant', title: 'Competitive GeM tender', description: '₹15 lakh desktop computer purchase with a documented award process.' },
  { id: 'violation', title: 'Restricted competition', description: '₹60 lakh equipment purchase through a limited tender outside GeM.' },
  { id: 'emergency', title: 'Emergency sourcing', description: '₹85 lakh medical equipment purchase with an incomplete approval record.' },
]

const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })

export default function Home() {
  const [selectedCase, setSelectedCase] = useState<ProcurementCase | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [progressMessage, setProgressMessage] = useState('')
  const [inputMode, setInputMode] = useState(false)
  const [error, setError] = useState('')
  const [loadingSample, setLoadingSample] = useState<string | null>(null)
  const [agentStatus, setAgentStatus] = useState<Partial<Record<Agent, AgentState>>>({})
  const socket = useRef<WebSocket | null>(null)
  const startedAt = useRef<number | null>(null)
  const sampleRequest = useRef<AbortController | null>(null)
  const report = useRef<HTMLDivElement>(null)

  useEffect(() => () => {
    const current = socket.current
    socket.current = null
    current?.close()
    sampleRequest.current?.abort()
  }, [])

  useEffect(() => {
    if (result) report.current?.focus({ preventScroll: true })
  }, [result])

  useEffect(() => {
    if (!analyzing) return
    const interval = window.setInterval(updateElapsed, 250)
    return () => window.clearInterval(interval)
  }, [analyzing])

  function updateElapsed() {
    if (startedAt.current !== null) {
      setElapsedSeconds(Math.floor((performance.now() - startedAt.current) / 1000))
    }
  }

  function selectCase(caseData: ProcurementCase) {
    setSelectedCase(caseData)
    setResult(null)
    setAgentStatus({})
    setError('')
    setInputMode(false)
  }

  function goHome() {
    const current = socket.current
    socket.current = null
    current?.close()
    sampleRequest.current?.abort()
    setLoadingSample(null)
    setAnalyzing(false)
    setSelectedCase(null)
    setInputMode(false)
    setResult(null)
    setError('')
  }

  async function fetchSample(id: string) {
    if (sampleRequest.current) return
    const controller = new AbortController()
    sampleRequest.current = controller
    setLoadingSample(id)
    setError('')
    try {
      const response = await fetch(`${API_URL}/sample-case-${id}`, { signal: controller.signal })
      selectCase(await readResponse<ProcurementCase>(response))
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof TypeError
        ? 'Cannot reach the backend. Start FastAPI and try again.' : (error as Error).message)
    } finally {
      sampleRequest.current = null
      if (!controller.signal.aborted) setLoadingSample(null)
    }
  }

  function startAnalysis() {
    if (!selectedCase || socket.current) return
    startedAt.current = performance.now()
    setElapsedSeconds(0)
    setAnalyzing(true)
    setResult(null)
    setError('')
    setAgentStatus({})
    setProgressMessage('Connecting to the assessment server…')

    let connection: WebSocket
    try {
      connection = new WebSocket(`${API_URL.replace(/^http/, 'ws')}/ws/analyze`)
    } catch {
      setError('The backend URL is invalid. Check the frontend configuration.')
      setAnalyzing(false)
      return
    }
    socket.current = connection

    function finish(message = '') {
      if (socket.current !== connection) return
      socket.current = null
      updateElapsed()
      setError(message)
      setAnalyzing(false)
      connection.close()
    }

    connection.onopen = () => {
      if (socket.current === connection) connection.send(JSON.stringify(selectedCase))
    }
    connection.onerror = () => finish('Cannot connect to the assessment server. Check that FastAPI is running and try again.')
    connection.onclose = () => finish('The assessment connection closed early. Run the assessment again.')
    connection.onmessage = event => {
      if (socket.current !== connection) return
      try {
        const update: AnalysisEvent = JSON.parse(event.data)
        switch (update.status) {
          case 'info':
            setProgressMessage(update.message)
            break
          case 'progress':
            setAgentStatus(previous => ({ ...previous, [update.agent]: update.state }))
            if (update.state === 'analyzing') setProgressMessage(`${AGENTS[update.agent]} evaluation is in progress.`)
            if (update.state === 'failed') setProgressMessage(`${AGENTS[update.agent]} could not finish. ${update.message || ''}`)
            break
          case 'error':
            finish(update.message?.trim() || 'The assessment could not finish. Check FastAPI and Ollama, then retry.')
            break
          case 'complete':
            if (!update.result?.verdict || !update.result.agent_opinions) {
              finish('The backend did not send a complete assessment report. Try again.')
              break
            }
            setResult(update.result)
            finish()
            break
          default:
            finish('The backend sent an unexpected progress message. Reload the app and retry.')
        }
      } catch {
        finish('The backend sent an unreadable assessment message. Try the review again.')
      }
    }
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800 bg-slate-900 text-white">
        <nav aria-label="Main navigation" className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-8">
          <button onClick={goHome} className="flex items-center gap-3 rounded-md text-left">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-teal-400 text-slate-900"><ShieldCheck className="h-6 w-6" aria-hidden="true" /></span>
            <span className="text-lg font-semibold tracking-tight">ProcureGuard AI</span>
          </button>
          {(selectedCase || inputMode) && <button onClick={goHome} className="text-sm font-medium text-slate-200 hover:text-teal-300 print:hidden">Workspace</button>}
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-4 pb-12 pt-6 sm:px-8 sm:pt-9">
        {!selectedCase && !inputMode && (
          <>
            <section className="hero rounded-2xl px-6 py-9 text-white sm:px-10 sm:py-12">
              <h1 className="max-w-3xl text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">{PROJECT_TITLE}</h1>
              <p className="mt-4 text-teal-200">{TAGLINE}</p>
              <button onClick={() => { setInputMode(true); setError('') }} disabled={loadingSample !== null} className="mt-6 inline-flex items-center gap-2 rounded-lg bg-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-900 hover:bg-teal-400 disabled:opacity-50">
                <FilePlus2 className="h-4 w-4" aria-hidden="true" /> New assessment
              </button>
            </section>
            <section aria-labelledby="sample-heading" className="mt-8">
              <h2 id="sample-heading" className="mb-3 text-lg font-semibold">Sample cases</h2>
              <div className="grid gap-4 md:grid-cols-3">
                {samples.map(sample => (
                  <button key={sample.id} onClick={() => fetchSample(sample.id)} disabled={loadingSample !== null} className="panel group flex flex-col items-start gap-3 p-5 text-left hover:border-teal-500 disabled:cursor-wait">
                    <span className="icon-tile"><FileText className="h-5 w-5" aria-hidden="true" /></span>
                    <span className="text-base font-semibold">{sample.title}</span>
                    <span className="flex-1 text-sm leading-relaxed text-slate-600">{sample.description}</span>
                    <span className="flex items-center gap-2 text-sm font-semibold text-teal-800">
                      {loadingSample === sample.id ? 'Loading sample…' : 'Open sample'}
                      {loadingSample === sample.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
                    </span>
                  </button>
                ))}
              </div>
            </section>
            {error && <p className="error-message mt-4" role="alert">{error}</p>}
          </>
        )}

        {inputMode && (
          <CaseInputForm
            initialCase={selectedCase}
            onSubmit={selectCase}
            onCancel={() => setInputMode(false)}
          />
        )}

        {selectedCase && !inputMode && (
          <div className="grid items-start gap-5 lg:grid-cols-[17rem_minmax(0,1fr)] print:block">
            <aside className="panel p-5">
              <button onClick={goHome} className="mb-4 inline-flex items-center gap-2 text-sm font-medium text-teal-800 hover:underline print:hidden">
                <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to workspace
              </button>
              <h1 className="break-words text-lg font-semibold">{selectedCase.title}</h1>
              <p className="my-2 break-all font-mono text-xs text-slate-600">{selectedCase.tender_id}</p>
              <dl className="grid gap-3 text-sm">
                <div><dt className="text-slate-600">Department</dt><dd className="font-medium">{selectedCase.department}</dd></div>
                <div><dt className="text-slate-600">Estimated value</dt><dd className="font-medium">{currency.format(selectedCase.estimated_value)}</dd></div>
                <div><dt className="text-slate-600">Method</dt><dd className="font-medium">{METHODS[selectedCase.procurement_method]}</dd></div>
                <div><dt className="text-slate-600">Bids submitted for review</dt><dd className="font-medium">{selectedCase.bids.length}</dd></div>
              </dl>
              <div className="mt-5 flex flex-col gap-2 print:hidden">
                {analyzing ? (
                  <button className="button-secondary" onClick={() => {
                    const current = socket.current
                    socket.current = null
                    current?.close()
                    setAnalyzing(false)
                    setAgentStatus({})
                  }}>Cancel assessment</button>
                ) : (
                  <>
                    <button className="button-primary" onClick={startAnalysis}>
                      <FileCheck2 className="h-4 w-4" aria-hidden="true" /> {result || error ? 'Run assessment again' : 'Run assessment'}
                    </button>
                    <button className="button-secondary" onClick={() => { setInputMode(true); setError('') }}>Edit case details</button>
                  </>
                )}
              </div>
            </aside>

            <div ref={report} tabIndex={-1} className="min-w-0 outline-none">
              {error && <div className="error-message mb-4" role="alert">{error}</div>}
              {analyzing && (
                <section className="panel p-5 sm:p-6" aria-busy="true">
                  <h2 className="text-xl font-semibold">Assessment in progress</h2>
                  <p role="status" className="my-3 flex items-center gap-2 text-sm text-slate-700">
                    <Loader2 className="h-4 w-4 shrink-0 animate-spin text-teal-700" aria-hidden="true" /> {progressMessage}
                  </p>
                  <p className="mb-4 text-sm tabular-nums text-slate-600">
                    Elapsed time {Math.floor(elapsedSeconds / 60)}:{String(elapsedSeconds % 60).padStart(2, '0')}
                  </p>
                  <LiveDebate agentStatus={agentStatus} />
                </section>
              )}
              {result && <AssessmentReport result={result} caseData={selectedCase} />}
              {!analyzing && !result && !error && (
                <div className="panel flex items-start gap-3 p-5">
                  <span className="icon-tile"><FileCheck2 className="h-5 w-5" aria-hidden="true" /></span>
                  <div><h2 className="font-semibold">Ready for assessment</h2><p className="mt-1 text-sm text-slate-600">Check the case details, then run the assessment.</p></div>
                </div>
              )}
            </div>
          </div>
        )}
      </main>

      <footer className="border-t border-slate-200 px-4 py-5 text-center text-sm text-slate-600">
        ProcureGuard AI supports procurement reviews. Authorized officials and legal professionals retain responsibility for procurement decisions.
      </footer>
    </div>
  )
}
