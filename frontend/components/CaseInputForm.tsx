'use client'

import { FormEvent, ReactNode, useEffect, useRef, useState } from 'react'
import { ArrowLeft, Loader2, Plus, Trash2 } from 'lucide-react'
import SmartCaseInput from './SmartCaseInput'
import { API_URL, METHODS, ProcurementCase, readResponse, VendorBid } from './procurement'

const EMPTY_CASE: ProcurementCase = {
  tender_id: '', title: '', department: '', estimated_value: 0, procurement_method: 'open_tender',
  publication_date: null, bid_opening_date: null, bids: [], selected_vendor: '', selection_reason: '',
  documents_available: [], scope: 'unknown', gem_available: null, gem_used: null,
  exception_claimed: null, case_notes: '',
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="block min-w-0 space-y-1.5 text-sm font-medium"><span>{label}</span>{children}</label>
}

function YesNo({ label, value, onChange }: {
  label: string
  value?: boolean | null
  onChange: (value: boolean | null) => void
}) {
  return (
    <Field label={label}>
      <select className="field" value={value == null ? '' : String(value)} onChange={event => {
        const choice = event.target.value
        onChange(choice === '' ? null : choice === 'true')
      }}>
        <option value="">Unknown</option>
        <option value="true">Yes</option>
        <option value="false">No</option>
      </select>
    </Field>
  )
}

export default function CaseInputForm({ initialCase, onSubmit, onCancel }: {
  initialCase: ProcurementCase | null
  onSubmit: (data: ProcurementCase) => void
  onCancel: () => void
}) {
  const [mode, setMode] = useState<'manual' | 'json' | 'smart'>('manual')
  const [data, setData] = useState(initialCase || EMPTY_CASE)
  const [jsonInput, setJsonInput] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const request = useRef<AbortController | null>(null)

  useEffect(() => () => request.current?.abort(), [])

  function update<K extends keyof ProcurementCase>(key: K, value: ProcurementCase[K]) {
    setData(previous => ({ ...previous, [key]: value }))
  }

  function updateBid(index: number, change: Partial<VendorBid>) {
    setData(previous => ({
      ...previous,
      bids: previous.bids.map((bid, position) => position === index ? { ...bid, ...change } : bid),
    }))
  }

  async function validate(event: FormEvent) {
    event.preventDefault()
    if (request.current) return
    setError('')
    let payload: unknown = data
    if (mode === 'json') {
      try {
        payload = JSON.parse(jsonInput)
      } catch {
        setError('Enter valid JSON for one procurement case.')
        return
      }
    } else {
      payload = {
        ...data,
        documents_available: data.documents_available.map(value => value.trim()).filter(Boolean),
      }
    }

    const controller = new AbortController()
    request.current = controller
    setSaving(true)
    try {
      const response = await fetch(`${API_URL}/validate_case`, {
        method: 'POST', signal: controller.signal,
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      })
      onSubmit(await readResponse<ProcurementCase>(response))
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof TypeError
        ? 'Cannot reach FastAPI. Start the backend and try again.' : (error as Error).message)
    } finally {
      request.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  return (
    <section className="panel mx-auto max-w-4xl p-5 sm:p-7">
      <button onClick={onCancel} className="mb-4 flex items-center gap-2 text-sm font-medium text-teal-800 hover:underline">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Cancel editing
      </button>
      <h1 className="text-2xl font-semibold tracking-tight">{initialCase ? 'Edit procurement case' : 'New procurement case'}</h1>
      <p className="mt-2 text-sm text-slate-600">Enter the facts available for review. Leave unknown evidence blank.</p>
      <div className="my-5 flex flex-wrap gap-2" aria-label="Case input method">
        {([['manual', 'Manual form'], ['json', 'Paste JSON'], ['smart', 'Extract from text']] as const).map(([id, label]) => (
          <button key={id} type="button" className={mode === id ? 'button-primary' : 'button-secondary'}
            aria-pressed={mode === id} disabled={saving} onClick={() => { setMode(id); setError('') }}>
            {label}
          </button>
        ))}
      </div>

      {error && <p role="alert" className="error-message mb-4">{error}</p>}

      {mode === 'smart' ? <SmartCaseInput onParsed={caseData => { setData(caseData); setMode('manual') }} /> : (
        <form onSubmit={validate} className="space-y-6">
          {mode === 'json' ? (
            <Field label="Procurement case JSON">
              <textarea className="field min-h-64 font-mono" rows={12} value={jsonInput} onChange={event => setJsonInput(event.target.value)} required />
            </Field>
          ) : (
            <>
              <fieldset>
                <legend className="mb-3 font-semibold">Tender details</legend>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Tender ID"><input className="field" required maxLength={220} value={data.tender_id} onChange={e => update('tender_id', e.target.value)} /></Field>
                  <Field label="Department"><input className="field" required maxLength={220} value={data.department} onChange={e => update('department', e.target.value)} /></Field>
                  <div className="sm:col-span-2"><Field label="Tender title"><input className="field" required maxLength={220} value={data.title} onChange={e => update('title', e.target.value)} /></Field></div>
                  <Field label="Estimated value (₹)"><input className="field" type="number" required min="0.01" step="0.01" value={data.estimated_value || ''} onChange={e => update('estimated_value', Number(e.target.value))} /></Field>
                  <Field label="Procurement method">
                    <select className="field" value={data.procurement_method} onChange={e => update('procurement_method', e.target.value as ProcurementCase['procurement_method'])}>
                      {Object.entries(METHODS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                    </select>
                  </Field>
                  <Field label="Notice or procurement start date"><input className="field" type="date" value={data.publication_date || ''} onChange={e => update('publication_date', e.target.value || null)} /></Field>
                  <Field label="Date bidding documents became available"><input className="field" type="date" value={data.bid_documents_available_date || ''} onChange={e => update('bid_documents_available_date', e.target.value || null)} /></Field>
                  <Field label="Bid submission deadline"><input className="field" type="date" value={data.bid_submission_deadline || ''} onChange={e => update('bid_submission_deadline', e.target.value || null)} /></Field>
                  <Field label="Bid opening date"><input className="field" type="date" value={data.bid_opening_date || ''} onChange={e => update('bid_opening_date', e.target.value || null)} /></Field>
                </div>
              </fieldset>

              <fieldset className="border-t border-slate-200 pt-4">
                <legend className="font-semibold">Rule applicability and evidence</legend>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="sm:col-span-2">
                    <Field label="Procurement scope">
                      <select className="field" value={data.scope} onChange={e => update('scope', e.target.value as ProcurementCase['scope'])}>
                        <option value="unknown">Unknown or to be verified</option>
                        <option value="central_goods_standard">Standard domestic Central Government goods</option>
                        <option value="other">Services, works, state, autonomous, global or special procurement</option>
                      </select>
                    </Field>
                  </div>
                  <YesNo label="Item available on GeM" value={data.gem_available} onChange={value => update('gem_available', value)} />
                  <YesNo label="Purchase conducted on GeM" value={data.gem_used} onChange={value => update('gem_used', value)} />
                  {data.gem_used && (
                    <Field label="GeM purchasing route">
                      <select className="field" value={data.gem_purchase_mode || ''} onChange={e => update('gem_purchase_mode', e.target.value as ProcurementCase['gem_purchase_mode'] || null)}>
                        <option value="">Unknown</option>
                        <option value="bid_or_auction">Online bidding or reverse auction</option>
                        <option value="other">Other route</option>
                      </select>
                    </Field>
                  )}
                  <YesNo label="Notice published on both GeM and GeM-CPPP" value={data.portal_notice_published} onChange={value => update('portal_notice_published', value)} />
                  <YesNo label="Exception or exemption claimed" value={data.exception_claimed} onChange={value => update('exception_claimed', value)} />
                  {data.procurement_method === 'limited_tender' && (
                    <Field label="Registered suppliers invited">
                      <input className="field" type="number" min="0" step="1" value={data.registered_suppliers_invited ?? ''} onChange={e => update('registered_suppliers_invited', e.target.value === '' ? null : Number(e.target.value))} />
                    </Field>
                  )}
                  <Field label="Available records (one title per line)">
                    <textarea className="field" rows={4} value={data.documents_available.join('\n')} onChange={e => update('documents_available', e.target.value.split('\n'))} placeholder="Tender notice, evaluation record, award approval…" />
                  </Field>
                  <Field label="Evidence notes and exception rationale">
                    <textarea className="field" rows={4} maxLength={1800} value={data.case_notes} onChange={e => update('case_notes', e.target.value)} placeholder="Record the relevant facts, supporting approvals and rationale." />
                  </Field>
                </div>
              </fieldset>

              <fieldset className="border-t border-slate-200 pt-4">
                <legend className="font-semibold">Bids and selection</legend>
                <div className="space-y-3">
                  {data.bids.map((bid, index) => (
                    <div key={index} className="grid gap-3 rounded-lg bg-slate-50 p-3 sm:grid-cols-[2fr_1fr_1fr_1fr_auto]">
                      <Field label="Vendor name"><input className="field" required maxLength={220} value={bid.vendor_name} onChange={e => updateBid(index, { vendor_name: e.target.value })} /></Field>
                      <Field label="Bid (₹)"><input className="field" type="number" required min="0.01" step="0.01" value={bid.bid_amount || ''} onChange={e => updateBid(index, { bid_amount: Number(e.target.value) })} /></Field>
                      <YesNo label="MSME declared" value={bid.is_msme} onChange={value => updateBid(index, { is_msme: value })} />
                      <Field label="Technical score"><input className="field" type="number" min="0" max="100" step="any" value={bid.technical_score ?? ''} onChange={e => updateBid(index, { technical_score: e.target.value === '' ? null : Number(e.target.value) })} /></Field>
                      <button className="button-secondary self-end" type="button" aria-label={`Remove bid ${index + 1}`} onClick={() => update('bids', data.bids.filter((_, position) => position !== index))}><Trash2 className="h-4 w-4" /></button>
                    </div>
                  ))}
                  <button type="button" className="button-secondary" disabled={data.bids.length >= 20} onClick={() => update('bids', [...data.bids, { vendor_name: '', bid_amount: 0, is_msme: null }])}>
                    <Plus className="h-4 w-4" aria-hidden="true" /> Add bid
                  </button>
                </div>
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  <Field label="Selected or recommended vendor"><input className="field" maxLength={220} value={data.selected_vendor} onChange={e => update('selected_vendor', e.target.value)} /></Field>
                  <Field label="Reason for selection"><textarea className="field" rows={2} maxLength={1800} value={data.selection_reason} onChange={e => update('selection_reason', e.target.value)} /></Field>
                </div>
              </fieldset>
            </>
          )}
          <button className="button-primary" type="submit" disabled={saving}>
            {saving && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />} {saving ? 'Validating case…' : 'Review case'}
          </button>
        </form>
      )}
    </section>
  )
}
