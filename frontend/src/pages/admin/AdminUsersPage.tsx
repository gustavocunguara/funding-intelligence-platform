import { useState } from 'react'
import { api } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { ROLE_LABELS } from '../../lib/labels'
import type { AdminUser, Page } from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { ErrorBox, Loading } from '../../components/ui'
import { formatDateTime } from './format'

const PAGE = 50

export function AdminUsersPage() {
  const { me } = useAuth()
  const [q, setQ] = useState('')
  const [offset, setOffset] = useState(0)
  const params = new URLSearchParams({
    limit: String(PAGE),
    offset: String(offset),
  })
  if (q.trim()) params.set('q', q.trim())
  const list = useApi<Page<AdminUser>>(`/admin/users?${params}`)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function act(fn: () => Promise<unknown>, ok: string) {
    setError(null)
    setNotice(null)
    try {
      await fn()
      setNotice(ok)
      list.reload()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  function update(u: AdminUser, body: Partial<AdminUser>, ok: string) {
    return act(() => api(`/admin/users/${u.id}`, { method: 'PATCH', body }), ok)
  }

  function resetPassword(u: AdminUser) {
    const password = prompt(
      `Nova palavra-passe para ${u.email} (mínimo 10 caracteres).\nComunique-a à pessoa por um canal seguro.`,
    )
    if (!password) return
    void act(
      () =>
        api(`/admin/users/${u.id}/password`, {
          method: 'POST',
          body: { password },
        }),
      `Palavra-passe de ${u.email} alterada.`,
    )
  }

  return (
    <div className="stack">
      <h1>Utilizadores</h1>
      <div className="filters">
        <input
          type="search"
          placeholder="Pesquisar por nome ou email"
          aria-label="Pesquisar utilizadores"
          value={q}
          onChange={(e) => {
            setQ(e.target.value)
            setOffset(0)
          }}
        />
        {list.data && (
          <span className="muted">{list.data.total} utilizador(es)</span>
        )}
      </div>
      <ErrorBox message={error ?? list.error} />
      {notice && (
        <div className="notice" role="status">
          {notice}
        </div>
      )}
      {list.loading && !list.data && <Loading />}
      <div className="table-wrap card">
        <table className="table">
          <thead>
            <tr>
              <th>Utilizador</th>
              <th>Organizações</th>
              <th>Último acesso</th>
              <th>Estado</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {list.data?.items.map((u) => {
              const self = u.id === me?.user.id
              return (
                <tr key={u.id} className={u.is_active ? '' : 'row-off'}>
                  <td>
                    {u.full_name}
                    {u.is_superuser && (
                      <span className="pill pill-accent">Superadmin</span>
                    )}
                    <div className="muted small">{u.email}</div>
                  </td>
                  <td className="small">
                    {u.memberships.length === 0 && (
                      <span className="muted">—</span>
                    )}
                    {u.memberships.map((m) => (
                      <div key={m.organization_id}>
                        {m.organization_name}{' '}
                        <span className="muted">({ROLE_LABELS[m.role]})</span>
                      </div>
                    ))}
                  </td>
                  <td className="small">
                    {formatDateTime(u.last_login_at)}
                    <div className="muted">
                      registo {formatDateTime(u.created_at)}
                    </div>
                  </td>
                  <td>{u.is_active ? 'Activo' : 'Desactivado'}</td>
                  <td className="right actions">
                    {self ? (
                      <span className="muted small">a sua conta</span>
                    ) : (
                      <>
                        <button
                          className="btn-ghost"
                          onClick={() =>
                            confirm(
                              u.is_active
                                ? `Desactivar ${u.email}? A pessoa perde o acesso de imediato.`
                                : `Reactivar ${u.email}?`,
                            ) &&
                            update(
                              u,
                              { is_active: !u.is_active },
                              u.is_active
                                ? `${u.email} desactivado.`
                                : `${u.email} reactivado.`,
                            )
                          }
                        >
                          {u.is_active ? 'Desactivar' : 'Reactivar'}
                        </button>
                        <button
                          className="btn-ghost"
                          onClick={() =>
                            confirm(
                              u.is_superuser
                                ? `Retirar o acesso de superadministrador a ${u.email}?`
                                : `Dar acesso TOTAL de superadministrador a ${u.email}?`,
                            ) &&
                            update(
                              u,
                              { is_superuser: !u.is_superuser },
                              'Permissões actualizadas.',
                            )
                          }
                        >
                          {u.is_superuser
                            ? 'Retirar superadmin'
                            : 'Tornar superadmin'}
                        </button>
                        <button
                          className="btn-ghost"
                          onClick={() => resetPassword(u)}
                        >
                          Nova palavra-passe
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      {list.data && list.data.total > PAGE && (
        <div className="pager">
          <button
            className="btn-ghost"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE))}
          >
            Anterior
          </button>
          <button
            className="btn-ghost"
            disabled={offset + PAGE >= list.data.total}
            onClick={() => setOffset(offset + PAGE)}
          >
            Seguinte
          </button>
        </div>
      )}
    </div>
  )
}
