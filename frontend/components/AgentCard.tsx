import { Building2, Eye, Leaf, Loader2, Scale, ShieldCheck, Workflow } from 'lucide-react'
import { AGENTS, Agent, AgentOpinion, AgentState } from './procurement'

const icons = {
  transparency: Eye,
  equity: Scale,
  legality: ShieldCheck,
  accountability: Building2,
  social_justice: Leaf,
  decision_synthesis: Workflow,
}

const statuses = {
  idle: 'Queued',
  analyzing: 'In progress',
  completed: 'Complete',
  failed: 'Unavailable',
}

export default function AgentCard({ name, status, opinion, error }: {
  name: Agent
  status: AgentState
  opinion?: AgentOpinion
  error?: string
}) {
  const Icon = icons[name]
  return (
    <article className={`panel p-4 ${status === 'analyzing' ? 'border-teal-500' : ''}`}>
      <div className="flex items-start gap-3">
        <span className="icon-tile shrink-0"><Icon className="h-4 w-4" aria-hidden="true" /></span>
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold text-slate-900">{AGENTS[name]}</h3>
          <p className={`mt-0.5 flex items-center gap-1.5 text-sm ${status === 'failed' ? 'text-rose-700' : 'text-slate-600'}`}>
            {status === 'analyzing' && <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />}
            {opinion ? (opinion.stance === 'clear' && !opinion.risk && !opinion.missing_information ? 'Clear in scope' : 'Review flagged') : statuses[status]}
          </p>
        </div>
        {opinion && <span className="shrink-0 text-sm font-semibold tabular-nums">{opinion.score}/100</span>}
      </div>
      {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
      {opinion && (
        <div className="mt-3 space-y-2 text-sm leading-relaxed text-slate-700">
          <p>{opinion.evidence}</p>
          {opinion.risk && <p><strong>Risk.</strong> {opinion.risk}</p>}
          {opinion.missing_information && <p><strong>Information needed.</strong> {opinion.missing_information}</p>}
          <p><strong>Recommendation.</strong> {opinion.recommendation}</p>
        </div>
      )}
    </article>
  )
}
