export const PROJECT_TITLE = 'Multi-Agent AI Framework for Ethical and Legally Compliant Procurement'
export const TAGLINE = 'Intelligent. Ethical. Transparent. Compliant.'

export const METHODS = {
  open_tender: 'Open tender',
  limited_tender: 'Limited tender',
  single_source: 'Single source',
} as const

export const AGENTS = {
  transparency: 'Transparency',
  equity: 'Equity',
  legality: 'Legality',
  accountability: 'Accountability',
  social_justice: 'Social Justice',
  decision_synthesis: 'Decision Synthesis',
} as const

export type Agent = keyof typeof AGENTS
export type AgentState = 'idle' | 'analyzing' | 'completed' | 'failed'

export interface VendorBid {
  vendor_name: string
  bid_amount: number
  is_msme: boolean | null
  technical_score?: number | null
}

export interface ProcurementCase {
  tender_id: string
  title: string
  department: string
  estimated_value: number
  procurement_method: keyof typeof METHODS
  publication_date: string | null
  bid_documents_available_date?: string | null
  bid_submission_deadline?: string | null
  bid_opening_date: string | null
  bids: VendorBid[]
  selected_vendor: string
  selection_reason: string
  documents_available: string[]
  scope: 'unknown' | 'central_goods_standard' | 'other'
  gem_available: boolean | null
  gem_used: boolean | null
  gem_purchase_mode?: 'bid_or_auction' | 'other' | null
  portal_notice_published?: boolean | null
  registered_suppliers_invited?: number | null
  exception_claimed: boolean | null
  case_notes: string
}

export interface AgentOpinion {
  agent: Agent
  stance: 'clear' | 'review'
  score: number
  evidence: string
  risk: string
  missing_information: string
  recommendation: string
}

export type ComplianceStatus = 'COMPLIANT' | 'NON_COMPLIANT' | 'REVIEW_REQUIRED' | 'INCOMPLETE'

export interface AnalysisResult {
  case_id: string
  agent_opinions: Partial<Record<Agent, AgentOpinion>>
  failed_agents: Partial<Record<Agent, string>>
  regulatory_references: { id: string; title: string; url: string; summary: string }[]
  synthesis: { summary: string; recommendation: string } | null
  verdict: {
    verdict: ComplianceStatus
    constitutional_score: number | null
    citizen_summary: string
    critical_issues: { reference_id: string; message: string; action: string }[]
    mandatory_actions: string[]
    missing_information: string[]
    risk_indicators: string[]
  }
}

export type AnalysisEvent =
  | { status: 'info'; message: string }
  | { status: 'progress'; agent: Agent; state: AgentState; message?: string }
  | { status: 'error'; message?: string }
  | { status: 'complete'; result: AnalysisResult }

export const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '')

export async function readResponse<T>(response: Response): Promise<T> {
  const payload = await response.json().catch(() => null)
  if (response.ok && payload !== null) return payload
  if (typeof payload?.detail === 'string') throw new Error(payload.detail)
  if (Array.isArray(payload?.detail) && payload.detail.length) {
    const issue = payload.detail[0]
    const field = issue.loc?.slice(1).join('.').replaceAll('_', ' ')
    throw new Error([field, issue.msg || 'Invalid case details.'].filter(Boolean).join(' · '))
  }
  throw new Error(`The backend returned HTTP ${response.status}. Try again.`)
}
