import AgentCard from './AgentCard'
import { AGENTS, Agent, AgentState, AnalysisResult } from './procurement'

export default function LiveDebate({ agentStatus, result }: {
  agentStatus: Partial<Record<Agent, AgentState>>
  result?: AnalysisResult
}) {
  const names = Object.keys(AGENTS) as Agent[]
  const completed = names.filter(name => agentStatus[name] === 'completed').length
  const failed = names.filter(name => agentStatus[name] === 'failed').length
  return (
    <section aria-label={result ? 'Agent findings' : 'Agent progress'}>
      {!result && (
        <div className="mb-4">
          <div className="mb-2 flex items-center justify-between text-sm">
            <label htmlFor="analysis-progress" className="font-medium text-slate-700">Agent progress</label>
            <span className="text-slate-600">{completed} of {names.length} completed{failed > 0 && ` · ${failed} unavailable`}</span>
          </div>
          <progress id="analysis-progress" className="block h-2 w-full" value={completed + failed} max={names.length} />
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-2">
        {names.map(name => (
          <AgentCard
            key={name}
            name={name}
            status={agentStatus[name] || 'idle'}
            opinion={result?.agent_opinions[name]}
            error={result?.failed_agents[name]}
          />
        ))}
      </div>
    </section>
  )
}
