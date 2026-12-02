import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { ROLE_LABELS } from '../lib/labels'
import type { Invitation, Member, Organization, Role } from '../lib/types'
import { useApi } from '../lib/useApi'
import { ErrorBox, Loading } from '../components/ui'

function ProfileForm({
  org,
  canEdit,
  onSaved,
}: {
  org: Organization
  canEdit: boolean
  onSaved: (o: Organization) => void
}) {
  const { taxonomy, refresh } = useAuth()
  const [sectors, setSectors] = useState<string[]>(org.sectors)
  const [error, setError] = useState<string | null>(null)
  const [msg, setMsg] = useState<string | null>(null)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    setError(null)
    try {
      const saved = await api<Organization>('/organizations/current', {
        method: 'PATCH',
        body: {
          name: f.get('name'),
          country: String(f.get('country')).toUpperCase(),
          org_type: f.get('org_type'),
          sectors,
          description: f.get('description'),
          website: f.get('website') || null,
        },
      })
      onSaved(saved)
      await refresh()
      setMsg('Perfil guardado')
      setTimeout(() => setMsg(null), 2500)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <form className="form card" onSubmit={onSubmit}>
      <h2>Perfil</h2>
      <fieldset disabled={!canEdit} className="form">
        <label>
          Nome
          <input name="name" defaultValue={org.name} required minLength={2} />
        </label>
        <div className="grid2">
          <label>
            País (código ISO, ex.: MZ)
            <input
              name="country"
              defaultValue={org.country}
              required
              pattern="[A-Za-z]{2}"
              maxLength={2}
            />
          </label>
          <label>
            Tipo de organização
            <select name="org_type" defaultValue={org.org_type}>
              {taxonomy &&
                Object.entries(taxonomy.org_types).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
            </select>
          </label>
        </div>
        <div>
          <span className="label">Sectores de actuação</span>
          <div className="chips">
            {taxonomy &&
              Object.entries(taxonomy.sectors).map(([k, v]) => (
                <label
                  key={k}
                  className={sectors.includes(k) ? 'chip on' : 'chip'}
                >
                  <input
                    type="checkbox"
                    checked={sectors.includes(k)}
                    onChange={(e) =>
                      setSectors(
                        e.target.checked
                          ? [...sectors, k]
                          : sectors.filter((s) => s !== k),
                      )
                    }
                  />
                  {v}
                </label>
              ))}
          </div>
        </div>
        <label>
          Descrição (missão, projectos, beneficiários — usada na análise por IA)
          <textarea
            name="description"
            rows={5}
            defaultValue={org.description}
            maxLength={5000}
          />
        </label>
        <label>
          Website
          <input name="website" type="url" defaultValue={org.website ?? ''} />
        </label>
        <ErrorBox message={error} />
        {canEdit && (
          <div className="row">
            <button className="btn">Guardar perfil</button>
            {msg && <span className="muted">{msg}</span>}
          </div>
        )}
      </fieldset>
    </form>
  )
}

function Team({
  isAdmin,
  isOwner,
  myId,
}: {
  isAdmin: boolean
  isOwner: boolean
  myId: string
}) {
  const members = useApi<Member[]>('/organizations/current/members')
  const invites = useApi<Invitation[]>(
    isAdmin ? '/organizations/current/invitations' : null,
  )
  const [error, setError] = useState<string | null>(null)

  async function act(fn: () => Promise<unknown>) {
    setError(null)
    try {
      await fn()
      members.reload()
      invites.reload()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <section className="card stack">
      <h2>Equipa</h2>
      <ErrorBox message={error} />
      {members.loading && <Loading />}
      <table className="table">
        <tbody>
          {members.data?.map((m) => (
            <tr key={m.user_id}>
              <td>
                {m.full_name}
                <div className="muted small">{m.email}</div>
              </td>
              <td>
                {isAdmin &&
                m.user_id !== myId &&
                (isOwner || m.role !== 'owner') ? (
                  <select
                    value={m.role}
                    aria-label={`Papel de ${m.full_name}`}
                    onChange={(e) =>
                      act(() =>
                        api(`/organizations/current/members/${m.user_id}`, {
                          method: 'PATCH',
                          body: { role: e.target.value as Role },
                        }),
                      )
                    }
                  >
                    {(isOwner
                      ? ['owner', 'admin', 'member']
                      : ['admin', 'member']
                    ).map((r) => (
                      <option key={r} value={r}>
                        {ROLE_LABELS[r as Role]}
                      </option>
                    ))}
                  </select>
                ) : (
                  ROLE_LABELS[m.role]
                )}
              </td>
              <td className="right">
                {isAdmin &&
                  m.user_id !== myId &&
                  (isOwner || m.role !== 'owner') && (
                    <button
                      className="btn-ghost"
                      onClick={() =>
                        confirm(`Remover ${m.full_name}?`) &&
                        act(() =>
                          api(`/organizations/current/members/${m.user_id}`, {
                            method: 'DELETE',
                          }),
                        )
                      }
                    >
                      Remover
                    </button>
                  )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {isAdmin && (
        <>
          <h3>Convidar</h3>
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault()
              const form = e.currentTarget
              const f = new FormData(form)
              act(async () => {
                await api('/organizations/current/invitations', {
                  method: 'POST',
                  body: { email: f.get('email'), role: f.get('role') },
                })
                form.reset()
              })
            }}
          >
            <input
              name="email"
              type="email"
              placeholder="email@exemplo.org"
              required
              aria-label="Email a convidar"
            />
            <select name="role" defaultValue="member" aria-label="Papel">
              <option value="member">Membro</option>
              <option value="admin">Administrador</option>
            </select>
            <button className="btn">Convidar</button>
          </form>
          <p className="muted small">
            A pessoa entra automaticamente na organização quando criar conta (ou
            entrar) com este email. Partilhe o endereço da plataforma com ela.
          </p>
          {invites.data && invites.data.length > 0 && (
            <ul className="plain">
              {invites.data.map((i) => (
                <li key={i.id} className="row">
                  {i.email} · {ROLE_LABELS[i.role]} · pendente
                  <button
                    className="btn-ghost"
                    onClick={() =>
                      act(() =>
                        api(`/organizations/current/invitations/${i.id}`, {
                          method: 'DELETE',
                        }),
                      )
                    }
                  >
                    Cancelar
                  </button>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  )
}

export function OrganizationPage() {
  const { current, me } = useAuth()
  const [params] = useSearchParams()
  const { data, error, loading, setData } = useApi<Organization>(
    '/organizations/current',
  )
  if (loading) return <Loading />
  if (!data || !current || !me) return <ErrorBox message={error} />
  const isAdmin = current.role !== 'member'
  return (
    <div className="stack">
      <h1>Organização</h1>
      {params.get('welcome') && (
        <div className="notice">
          Bem-vindo! Preencha o perfil da organização para receber recomendações
          de financiamento adequadas.
        </div>
      )}
      <div className="detail-grid">
        <ProfileForm org={data} canEdit={isAdmin} onSaved={setData} />
        <Team
          isAdmin={isAdmin}
          isOwner={current.role === 'owner'}
          myId={me.user.id}
        />
      </div>
    </div>
  )
}
