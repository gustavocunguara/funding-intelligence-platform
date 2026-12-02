import { Link } from 'react-router-dom'
import { STATUS_LABELS } from '../lib/labels'
import type { Opportunity, Tracking, TrackingStatus } from '../lib/types'
import { useApi } from '../lib/useApi'
import { Deadline, ErrorBox, Loading } from '../components/ui'

interface Item {
  opportunity: Opportunity
  tracking: Tracking
}

export function PipelinePage() {
  const { data, error, loading } = useApi<Item[]>('/pipeline')
  if (loading) return <Loading />
  if (!data) return <ErrorBox message={error} />
  if (data.length === 0)
    return (
      <div className="stack">
        <h1>Pipeline</h1>
        <p className="muted">
          Ainda não acompanha nenhuma oportunidade. Abra uma{' '}
          <Link to="/opportunities">oportunidade</Link> e adicione-a ao
          pipeline.
        </p>
      </div>
    )

  return (
    <div className="stack">
      <h1>Pipeline</h1>
      <div className="board">
        {(Object.keys(STATUS_LABELS) as TrackingStatus[]).map((s) => {
          const col = data.filter((i) => i.tracking.status === s)
          return (
            <div key={s} className="column">
              <h3>
                {STATUS_LABELS[s]} <span className="muted">{col.length}</span>
              </h3>
              {col.map((i) => (
                <Link
                  key={i.opportunity.id}
                  to={`/opportunities/${i.opportunity.id}`}
                  className="card mini"
                >
                  <strong>{i.opportunity.title}</strong>
                  <span className="muted small">{i.opportunity.funder}</span>
                  <Deadline date={i.opportunity.deadline} />
                </Link>
              ))}
            </div>
          )
        })}
      </div>
    </div>
  )
}
