import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../../lib/auth'
import { ROLE_LABELS, STATUS_LABELS } from '../../lib/labels'
import type {
  AdminOrg,
  AdminOrgDetail,
  Page,
  TrackingStatus,
} from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { ErrorBox, Loading } from '../../components/ui'
import { formatDateTime } from './format'

export function AdminOrganizationsPage() {
  const { taxonomy } = useAuth()
  const [q, setQ] = useState('')
  const params = new URLSearchParams({ limit: '200' })
  if (q.trim()) params.set('q', q.trim())
  const list = useApi<Page<AdminOrg>>(`/admin/organizations?${params}`)
  return (
    <div className="stack">
      <h1>Organizações</h1>
      <div className="filters">
        <input
          type="search"
          placeholder="Pesquisar por nome"
          aria-label="Pesquisar organizações"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        {list.data && (
          <span className="muted">{list.data.total} organização(ões)</span>
        )}
      </div>
      <ErrorBox message={list.error} />
      {list.loading && !list.data && <Loading />}
      <div className="table-wrap card">
        <table className="table">
          <thead>
            <tr>
              <th>Organização</th>
              <th>Perfil</th>
              <th className="right">Membros</th>
              <th className="right">Pipeline</th>
              <th className="right">IA (mês)</th>
              <th>Criada</th>
            </tr>
          </thead>
          <tbody>
            {list.data?.items.map((o) => (
              <tr key={o.id}>
                <td>
                  <Link to={`/admin/organizations/${o.id}`}>{o.name}</Link>
                  <div className="muted small">
                    {o.country} ·{' '}
                    {taxonomy?.org_types[o.org_type] ?? o.org_type}
                  </div>
                </td>
                <td>
                  {o.profile_complete ? (
                    <span className="pill pill-accent">Completo</span>
                  ) : (
                    <span className="pill pill-muted">Incompleto</span>
                  )}
                </td>
                <td className="right">{o.member_count}</td>
                <td className="right">{o.tracking_count}</td>
                <td className="right">{o.ai_analyses_this_month}</td>
                <td className="small">{formatDateTime(o.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function AdminOrganizationDetailPage() {
  const { id } = useParams()
  const { taxonomy } = useAuth()
  const {
    data: o,
    error,
    loading,
  } = useApi<AdminOrgDetail>(`/admin/organizations/${id}`)
  if (loading) return <Loading />
  if (!o) return <ErrorBox message={error} />
  const pipeline = Object.entries(o.pipeline_by_status)
  return (
    <div className="stack">
      <Link to="/admin/organizations">← Organizações</Link>
      <h1>{o.name}</h1>
      <p className="muted small">
        Vista só de leitura para apoio e supervisão. Alterações ao perfil e à
        equipa são feitas pelos administradores da própria organização.
      </p>
      <div className="detail-grid">
        <section className="card stack">
          <h2>Perfil</h2>
          <dl className="facts">
            <dt>País</dt>
            <dd>{o.country}</dd>
            <dt>Tipo</dt>
            <dd>{taxonomy?.org_types[o.org_type] ?? o.org_type}</dd>
            <dt>Sectores</dt>
            <dd>
              {o.sectors.length
                ? o.sectors.map((s) => taxonomy?.sectors[s] ?? s).join(', ')
                : '—'}
            </dd>
            <dt>Website</dt>
            <dd>
              {o.website ? (
                <a href={o.website} target="_blank" rel="noreferrer noopener">
                  {o.website}
                </a>
              ) : (
                '—'
              )}
            </dd>
            <dt>Criada</dt>
            <dd>{formatDateTime(o.created_at)}</dd>
          </dl>
          {o.description && <p className="prewrap">{o.description}</p>}
        </section>
        <section className="card stack">
          <h2>Equipa ({o.members.length})</h2>
          <table className="table">
            <tbody>
              {o.members.map((m) => (
                <tr key={m.user_id} className={m.is_active ? '' : 'row-off'}>
                  <td>
                    {m.full_name}
                    <div className="muted small">{m.email}</div>
                  </td>
                  <td>{ROLE_LABELS[m.role]}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {o.pending_invitations > 0 && (
            <p className="muted small">
              {o.pending_invitations} convite(s) pendente(s)
            </p>
          )}
          <h2>Pipeline</h2>
          {pipeline.length === 0 ? (
            <p className="muted">Sem oportunidades no pipeline.</p>
          ) : (
            <table className="table">
              <tbody>
                {pipeline.map(([s, n]) => (
                  <tr key={s}>
                    <td>{STATUS_LABELS[s as TrackingStatus] ?? s}</td>
                    <td className="right">{n}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="muted small">
            Análises de IA este mês: {o.ai_analyses_this_month}
          </p>
        </section>
      </div>
    </div>
  )
}
