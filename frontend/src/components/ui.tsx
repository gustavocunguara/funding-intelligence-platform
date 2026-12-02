import { Link } from 'react-router-dom'
import {
  daysUntil,
  formatAmount,
  formatDate,
  STATUS_LABELS,
} from '../lib/labels'
import type { OpportunityWithMatch } from '../lib/types'

export function ScoreBadge({
  score,
  eligible,
}: {
  score: number
  eligible: boolean
}) {
  const tone = !eligible
    ? 'bad'
    : score >= 70
      ? 'good'
      : score >= 45
        ? 'mid'
        : 'low'
  return (
    <span className={`score score-${tone}`} title="Pontuação de adequação">
      {eligible ? score : '—'}
    </span>
  )
}

export function Deadline({ date }: { date: string | null }) {
  const d = daysUntil(date)
  const urgent = d !== null && d <= 14
  return (
    <span className={urgent ? 'deadline urgent' : 'deadline'}>
      {formatDate(date)}
      {d !== null && d >= 0 && ` · ${d === 0 ? 'hoje' : `${d} dias`}`}
    </span>
  )
}

export function OpportunityCard({ item }: { item: OpportunityWithMatch }) {
  const o = item.opportunity
  return (
    <Link to={`/opportunities/${o.id}`} className="card opp-card">
      <ScoreBadge score={item.match.score} eligible={item.match.eligible} />
      <div className="opp-main">
        <h3>{o.title}</h3>
        <p className="muted">
          {o.funder} · {formatAmount(o.amount_min, o.amount_max, o.currency)}
        </p>
        {o.summary && <p className="opp-summary">{o.summary}</p>}
      </div>
      <div className="opp-side">
        <Deadline date={o.deadline} />
        {item.tracking && (
          <span className="pill">{STATUS_LABELS[item.tracking.status]}</span>
        )}
      </div>
    </Link>
  )
}

export function ErrorBox({ message }: { message: string | null }) {
  if (!message) return null
  return (
    <div className="error" role="alert">
      {message}
    </div>
  )
}

export function Loading() {
  return <p className="muted">A carregar…</p>
}
