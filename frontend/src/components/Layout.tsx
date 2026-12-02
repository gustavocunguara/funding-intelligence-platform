import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'

export function Layout() {
  const { me, current, selectOrg, logout } = useAuth()
  const navigate = useNavigate()
  if (!me) return null

  return (
    <div className="shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          Funding<span>Intelligence</span>
        </NavLink>
        <nav className="nav">
          <NavLink to="/" end>
            Painel
          </NavLink>
          <NavLink to="/opportunities">Oportunidades</NavLink>
          <NavLink to="/pipeline">Pipeline</NavLink>
          <NavLink to="/organization">Organização</NavLink>
          {me.user.is_superuser && <NavLink to="/admin">Superadmin</NavLink>}
        </nav>
        <div className="topbar-right">
          {me.memberships.length > 1 ? (
            <select
              aria-label="Organização activa"
              value={current?.organization_id}
              onChange={(e) => selectOrg(e.target.value)}
            >
              {me.memberships.map((m) => (
                <option key={m.organization_id} value={m.organization_id}>
                  {m.organization_name}
                </option>
              ))}
            </select>
          ) : (
            <span className="muted">{current?.organization_name}</span>
          )}
          <button
            className="btn-ghost"
            onClick={async () => {
              await logout()
              navigate('/login')
            }}
          >
            Sair
          </button>
        </div>
      </header>
      <main className="content" key={current?.organization_id}>
        <Outlet />
      </main>
    </div>
  )
}
