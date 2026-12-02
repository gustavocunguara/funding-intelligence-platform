import type { AuditEvent } from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { ErrorBox, Loading } from '../../components/ui'
import { formatDateTime } from './format'

const ACTION_LABELS: Record<string, string> = {
  'user.update': 'Utilizador',
  'user.password_reset': 'Palavra-passe',
  'opportunity.create': 'Oportunidade criada',
  'opportunity.update': 'Oportunidade editada',
  'opportunity.delete': 'Oportunidade apagada',
  'opportunity.import': 'Importação CSV',
}

export function AdminAuditPage() {
  const { data, error, loading } = useApi<AuditEvent[]>(
    '/admin/audit?limit=500',
  )
  return (
    <div className="stack">
      <h1>Registo de actividade</h1>
      <p className="muted">
        Todas as acções dos superadministradores ficam registadas aqui e não
        podem ser apagadas pela aplicação.
      </p>
      <ErrorBox message={error} />
      {loading && <Loading />}
      {data?.length === 0 && (
        <p className="muted">Ainda não há acções registadas.</p>
      )}
      {data && data.length > 0 && (
        <div className="table-wrap card">
          <table className="table">
            <thead>
              <tr>
                <th>Quando</th>
                <th>Quem</th>
                <th>Tipo</th>
                <th>O quê</th>
              </tr>
            </thead>
            <tbody>
              {data.map((e) => (
                <tr key={e.id}>
                  <td className="small nowrap">
                    {formatDateTime(e.created_at)}
                  </td>
                  <td className="small">{e.actor_email}</td>
                  <td>
                    <span className="pill">
                      {ACTION_LABELS[e.action] ?? e.action}
                    </span>
                  </td>
                  <td>{e.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
