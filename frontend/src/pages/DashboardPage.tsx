import { Link } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { STATUS_LABELS } from '../lib/labels'
import type { Dashboard, TrackingStatus } from '../lib/types'
import { useApi } from '../lib/useApi'
import { ErrorBox, Loading, OpportunityCard } from '../components/ui'

export function DashboardPage() {
  const { current } = useAuth()
  const { data, error, loading } = useApi<Dashboard>('/dashboard')
  if (loading) return <Loading />
  if (!data) return <ErrorBox message={error} />

  const pipelineTotal = Object.values(data.pipeline_counts).reduce(
    (a, b) => a + (b ?? 0),
    0,
  )
  return (
    <div className="stack">
      <h1>{current?.organization_name}</h1>
      {!data.profile_complete && (
        <div className="notice">
          Complete o <Link to="/organization">perfil da organização</Link>{' '}
          (país, tipo e sectores) para recomendações mais precisas.
        </div>
      )}
      <div className="stats">
        <div className="stat">
          <span className="stat-value">{data.eligible_opportunities}</span>
          <span className="stat-label">Oportunidades elegíveis</span>
        </div>
        <div className="stat">
          <span className="stat-value">{data.closing_soon.length}</span>
          <span className="stat-label">Prazos nos próximos 30 dias</span>
        </div>
        <div className="stat">
          <span className="stat-value">{pipelineTotal}</span>
          <span className="stat-label">No pipeline</span>
        </div>
        <div className="stat">
          <span className="stat-value">
            {data.pipeline_counts.submitted ?? 0}
          </span>
          <span className="stat-label">Candidaturas submetidas</span>
        </div>
      </div>

      <section>
        <div className="section-head">
          <h2>Melhores oportunidades para si</h2>
          <Link to="/opportunities">Ver todas</Link>
        </div>
        {data.top_matches.length === 0 ? (
          <p className="muted">
            Ainda não há oportunidades elegíveis para o seu perfil.
          </p>
        ) : (
          <div className="list">
            {data.top_matches.map((i) => (
              <OpportunityCard key={i.opportunity.id} item={i} />
            ))}
          </div>
        )}
      </section>

      {data.closing_soon.length > 0 && (
        <section>
          <h2>Prazos a aproximar-se</h2>
          <div className="list">
            {data.closing_soon.map((i) => (
              <OpportunityCard key={i.opportunity.id} item={i} />
            ))}
          </div>
        </section>
      )}

      {pipelineTotal > 0 && (
        <section>
          <h2>Pipeline</h2>
          <div className="pills">
            {(Object.keys(STATUS_LABELS) as TrackingStatus[])
              .filter((s) => data.pipeline_counts[s])
              .map((s) => (
                <span key={s} className="pill">
                  {STATUS_LABELS[s]}: {data.pipeline_counts[s]}
                </span>
              ))}
          </div>
        </section>
      )}
    </div>
  )
}
