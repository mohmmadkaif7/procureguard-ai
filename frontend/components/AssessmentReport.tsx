import { AlertTriangle, CheckCircle2, CircleHelp, Printer } from 'lucide-react'
import CrossExamine from './CrossExamine'
import LiveDebate from './LiveDebate'
import { AGENTS, Agent, AgentState, AnalysisResult, ComplianceStatus, ProcurementCase } from './procurement'

const statuses: Record<ComplianceStatus, { label: string; style: string }> = {
  COMPLIANT: { label: 'Compliant within scope', style: 'bg-teal-50 text-teal-800' },
  NON_COMPLIANT: { label: 'Non-compliant', style: 'bg-rose-50 text-rose-800' },
  REVIEW_REQUIRED: { label: 'Review required', style: 'bg-amber-50 text-amber-900' },
  INCOMPLETE: { label: 'Assessment incomplete', style: 'bg-slate-100 text-slate-800' },
}

function ReportList({ title, entries }: { title: string; entries: string[] }) {
  if (!entries.length) return null
  return (
    <section className="panel p-5">
      <h2 className="font-semibold">{title}</h2>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-700">
        {entries.map((entry, index) => <li key={index}>{entry}</li>)}
      </ul>
    </section>
  )
}

export default function AssessmentReport({ result, caseData }: { result: AnalysisResult; caseData: ProcurementCase }) {
  const verdict = result.verdict
  const status = statuses[verdict.verdict]
  const StatusIcon = verdict.verdict === 'COMPLIANT' ? CheckCircle2
    : verdict.verdict === 'NON_COMPLIANT' ? AlertTriangle : CircleHelp
  const agentStatus: Partial<Record<Agent, AgentState>> = {}
  for (const name of Object.keys(AGENTS) as Agent[]) {
    agentStatus[name] = result.failed_agents[name] ? 'failed' : 'completed'
  }

  return (
    <div className="min-w-0 space-y-5" aria-label="Assessment report">
      <section className="panel overflow-hidden">
        <div className="bg-slate-900 px-5 py-5 text-white sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-semibold">Procurement assessment</h2>
            <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-2 rounded-lg border border-slate-500 px-3 py-2 text-sm font-medium hover:bg-slate-800 print:hidden">
              <Printer className="h-4 w-4" aria-hidden="true" /> Print report
            </button>
          </div>
        </div>
        <div className="p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <span className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold ${status.style}`}>
              <StatusIcon className="h-4 w-4" aria-hidden="true" /> {status.label}
            </span>
            <div className="text-right">
              <div className="text-2xl font-semibold tabular-nums">
                {verdict.constitutional_score === null ? 'Unavailable' : `${verdict.constitutional_score}/100`}
              </div>
              <div className="text-xs text-slate-600">Advisory agent score</div>
            </div>
          </div>
          <p className="mt-4 leading-relaxed text-slate-700">{verdict.citizen_summary}</p>
          {result.synthesis && (
            <div className="mt-4 rounded-lg bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
              <h3 className="mb-1 font-semibold text-slate-900">Decision Synthesis</h3>
              <p>{result.synthesis.summary}</p>
              <p className="mt-2">{result.synthesis.recommendation}</p>
            </div>
          )}
        </div>
      </section>

      {verdict.critical_issues.length > 0 && (
        <section className="panel border-rose-200 p-5">
          <h2 className="font-semibold text-rose-800">Mandatory violations identified</h2>
          <ul className="mt-3 space-y-3 text-sm leading-relaxed">
            {verdict.critical_issues.map((issue, index) => {
              const reference = result.regulatory_references.find(item => item.id === issue.reference_id)
              return (
                <li key={index} className="border-l-2 border-rose-300 pl-3">
                  <p>{issue.message}</p>
                  <p className="text-slate-600">{issue.action}</p>
                  {reference && <a className="source-link mt-1 inline-block" href={reference.url} target="_blank" rel="noreferrer">{reference.title}</a>}
                </li>
              )
            })}
          </ul>
        </section>
      )}

      <ReportList title="Missing information and manual checks" entries={verdict.missing_information} />
      <ReportList title="Agent risk indicators" entries={verdict.risk_indicators} />
      <ReportList title="Recommended actions" entries={verdict.mandatory_actions} />

      <div>
        <h2 className="mb-3 text-lg font-semibold">Agent findings</h2>
        <LiveDebate agentStatus={agentStatus} result={result} />
      </div>

      <details className="panel p-5" open>
        <summary className="cursor-pointer font-semibold">Verified source references</summary>
        <ul className="mt-3 space-y-3">
          {result.regulatory_references.map(source => (
            <li key={source.id} className="text-sm leading-relaxed">
              <a className="source-link font-medium" href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
              <p className="text-slate-600">{source.summary}</p>
            </li>
          ))}
        </ul>
      </details>

      {verdict.verdict !== 'INCOMPLETE' && <CrossExamine caseData={caseData} results={result} />}
    </div>
  )
}
