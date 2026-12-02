import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
import { FIT_LABELS, formatAmount, STATUS_LABELS } from '../lib/labels'
import type {
  AnalysisOut,
  OpportunityWithMatch,
  Tracking,
  TrackingStatus,
} from '../lib/types'
import { useApi } from '../lib/useApi'
import { Deadline, ErrorBox, Loading, ScoreBadge } from '../components/ui'

function List({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <div>
      <h4>{title}</h4>
      <ul>
        {items.map((x, i) => (
          <li key={i}>{x}</li>
        ))}
      </ul>
    </div>
  )
}

function AnalysisPanel({ opportunityId }: { opportunityId: string }) {
  const [analysis, setAnalysis] = useState<AnalysisOut | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const usage = useApi<{
    enabled: boolean
    used_this_month: number
    monthly_limit: number
  }>('/ai/usage')

  useEffect(() => {
    api<AnalysisOut>(`/opportunities/${opportunityId}/analysis`)
      .then(setAnalysis)
      .catch((e: ApiError) => e.status !== 404 && setError(e.message))
  }, [opportunityId])

  async function run() {
    setBusy(true)
    setError(null)
    try {
      setAnalysis(
        await api<AnalysisOut>(`/opportunities/${opportunityId}/analysis`, {
          method: 'POST',
        }),
      )
      usage.reload()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (usage.data && !usage.data.enabled && !analysis) return null
  return (
    <section className="card">
      <div className="section-head">
        <h2>Análise por IA</h2>
        {usage.data?.enabled && (
          <button className="btn" onClick={run} disabled={busy}>
            {busy
              ? 'A analisar… (pode demorar ~1 min)'
              : analysis
                ? 'Reanalisar'
                : 'Analisar adequação'}
          </button>
        )}
      </div>
      {usage.data && (
        <p className="muted small">
          {usage.data.used_this_month}/{usage.data.monthly_limit} análises
          usadas este mês
        </p>
      )}
      <ErrorBox message={error} />
      {analysis && (
        <div className="analysis">
          <p>
            <span className={`fit fit-${analysis.analysis.fit_level}`}>
              Adequação {FIT_LABELS[analysis.analysis.fit_level]}
            </span>
          </p>
          <p>{analysis.analysis.summary}</p>
          <div className="grid2">
            <List title="Pontos fortes" items={analysis.analysis.strengths} />
            <List title="Lacunas e riscos" items={analysis.analysis.gaps} />
            <List
              title="Próximos passos"
              items={analysis.analysis.next_steps}
            />
            <List
              title="A confirmar"
              items={analysis.analysis.questions_to_verify}
            />
          </div>
          <p className="muted small">
            Gerado por IA ({analysis.model}) — confirme sempre os requisitos no
            edital oficial.
          </p>
        </div>
      )}
    </section>
  )
}

function TrackingPanel({
  opportunityId,
  tracking,
  onChange,
}: {
  opportunityId: string
  tracking: Tracking | null
  onChange: (t: Tracking | null) => void
}) {
  const [status, setStatus] = useState<TrackingStatus>(
    tracking?.status ?? 'interested',
  )
  const [notes, setNotes] = useState(tracking?.notes ?? '')
  const [msg, setMsg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function save() {
    setError(null)
    try {
      const t = await api<Tracking>(
        `/opportunities/${opportunityId}/tracking`,
        {
          method: 'PUT',
          body: { status, notes },
        },
      )
      onChange(t)
      setMsg('Guardado')
      setTimeout(() => setMsg(null), 2000)
    } catch (e) {
      setError((e as Error).message)
    }
  }
  async function remove() {
    await api(`/opportunities/${opportunityId}/tracking`, { method: 'DELETE' })
    onChange(null)
    setStatus('interested')
    setNotes('')
  }

  return (
    <section className="card">
      <h2>Pipeline da organização</h2>
      <div className="form">
        <label>
          Estado
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as TrackingStatus)}
          >
            {Object.entries(STATUS_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Notas internas
          <textarea
            rows={4}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </label>
        <ErrorBox message={error} />
        <div className="row">
          <button className="btn" onClick={save}>
            {tracking ? 'Actualizar' : 'Adicionar ao pipeline'}
          </button>
          {tracking && (
            <button className="btn-ghost" onClick={remove}>
              Remover
            </button>
          )}
          {msg && <span className="muted">{msg}</span>}
        </div>
      </div>
    </section>
  )
}

export function OpportunityDetailPage() {
  const { id = '' } = useParams()
  const { taxonomy } = useAuth()
  const { data, error, loading, setData } = useApi<OpportunityWithMatch>(
    `/opportunities/${id}`,
  )
  if (loading) return <Loading />
  if (!data) return <ErrorBox message={error} />
  const o = data.opportunity
  const label = (vocab: Record<string, string> | undefined, keys: string[]) =>
    keys.map((k) => vocab?.[k] ?? k).join(', ') || 'Sem restrição'

  return (
    <div className="stack">
      <Link to="/opportunities" className="muted">
        ← Oportunidades
      </Link>
      <div className="detail-head">
        <ScoreBadge score={data.match.score} eligible={data.match.eligible} />
        <div>
          <h1>{o.title}</h1>
          <p className="muted">
            {o.funder} ·{' '}
            {taxonomy?.funding_types[o.funding_type] ?? o.funding_type}
          </p>
        </div>
      </div>

      <div className="detail-grid">
        <div className="stack">
          <section className="card">
            <dl className="facts">
              <dt>Prazo</dt>
              <dd>
                <Deadline date={o.deadline} />
              </dd>
              <dt>Montante</dt>
              <dd>{formatAmount(o.amount_min, o.amount_max, o.currency)}</dd>
              <dt>Países</dt>
              <dd>{o.countries.join(', ') || 'Sem restrição'}</dd>
              <dt>Sectores</dt>
              <dd>{label(taxonomy?.sectors, o.sectors)}</dd>
              <dt>Quem pode candidatar-se</dt>
              <dd>{label(taxonomy?.org_types, o.eligible_org_types)}</dd>
            </dl>
            {o.url && (
              <a
                href={o.url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn"
              >
                Ver edital oficial ↗
              </a>
            )}
          </section>
          {(o.summary || o.description) && (
            <section className="card">
              <h2>Descrição</h2>
              {o.summary && <p>{o.summary}</p>}
              {o.description && <p className="prewrap">{o.description}</p>}
            </section>
          )}
          <AnalysisPanel opportunityId={o.id} />
        </div>
        <div className="stack">
          <section className="card">
            <h2>Porque aparece aqui</h2>
            <ul className="reasons">
              {data.match.reasons.map((r) => (
                <li key={r} className="ok">
                  {r}
                </li>
              ))}
              {data.match.warnings.map((w) => (
                <li key={w} className="warn">
                  {w}
                </li>
              ))}
            </ul>
          </section>
          <TrackingPanel
            opportunityId={o.id}
            tracking={data.tracking}
            onChange={(t) => setData({ ...data, tracking: t })}
          />
        </div>
      </div>
    </div>
  )
}
