import { Link } from 'react-router-dom'
import { STATUS_LABELS } from '../../lib/labels'
import type { AdminOverview, AuditEvent, TrackingStatus } from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { ErrorBox, Loading } from '../../components/ui'
import { formatDateTime, formatNumber } from './format'

function Stat({
  value,
  label,
  hint,
}: {
  value: number
  label: string
  hint?: string
}) {
  return (
    <div className="stat">
      <span className="stat-value">{formatNumber(value)}</span>
      <span className="stat-label">{label}</span>
      {hint && <span className="muted small">{hint}</span>}
    </div>
  )
}

export function AdminOverviewPage() {
  const { data: o, error, loading } = useApi<AdminOverview>('/admin/overview')
  const audit = useApi<AuditEvent[]>('/admin/audit?limit=8')
  if (loading) return <Loading />
  if (!o) return <ErrorBox message={error} />
  const pipeline = Object.entries(o.pipeline_by_status)
  return (
    <div className="stack">
      <h1>Visão geral</h1>

      <h2>Utilizadores e organizações</h2>
      <div className="stats">
        <Stat
          value={o.users}
          label="Utilizadores"
          hint={`${o.active_users} activos · ${o.superusers} superadmin`}
        />
        <Stat
          value={o.signups_last_7_days}
          label="Novos (7 dias)"
          hint={`${o.signups_last_30_days} nos últimos 30 dias`}
        />
        <Stat value={o.active_users_last_7_days} label="Entraram (7 dias)" />
        <Stat
          value={o.organizations}
          label="Organizações"
          hint={`${o.organizations_with_complete_profile} com perfil completo`}
        />
      </div>

      <h2>Financiamento e uso</h2>
      <div className="stats">
        <Stat
          value={o.open_opportunities}
          label="Oportunidades abertas"
          hint={`${o.opportunities} no catálogo`}
        />
        <Stat value={o.trackings} label="Itens em pipelines" />
        <Stat
          value={o.pipeline_by_status.submitted ?? 0}
          label="Candidaturas submetidas"
          hint={`${o.pipeline_by_status.won ?? 0} ganhas`}
        />
        <Stat
          value={o.ai_analyses_this_month}
          label="Análises IA (mês)"
          hint={`${formatNumber(o.ai_tokens_this_month)} tokens`}
        />
      </div>

      <div className="detail-grid">
        <section className="card">
          <h2>Pipeline de todas as organizações</h2>
          {pipeline.length === 0 ? (
            <p className="muted">Ainda nenhuma organização usa o pipeline.</p>
          ) : (
            <table className="table">
              <tbody>
                {pipeline.map(([status, n]) => (
                  <tr key={status}>
                    <td>{STATUS_LABELS[status as TrackingStatus] ?? status}</td>
                    <td className="right">{n}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        <section className="card">
          <div className="section-head">
            <h2>Actividade recente</h2>
            <Link to="/admin/audit">Ver tudo</Link>
          </div>
          {audit.data?.length === 0 && (
            <p className="muted">Ainda não há acções registadas.</p>
          )}
          <ul className="plain audit-list">
            {audit.data?.map((e) => (
              <li key={e.id}>
                {e.summary}
                <div className="muted small">
                  {e.actor_email} · {formatDateTime(e.created_at)}
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
