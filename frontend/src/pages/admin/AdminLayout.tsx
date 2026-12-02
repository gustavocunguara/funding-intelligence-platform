import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../../lib/auth'

const LINKS: [string, string][] = [
  ['/admin', 'Visão geral'],
  ['/admin/users', 'Utilizadores'],
  ['/admin/organizations', 'Organizações'],
  ['/admin/opportunities', 'Oportunidades'],
  ['/admin/audit', 'Registo de actividade'],
]

/** Platform back-office for superusers. Works without belonging to any organization. */
export function AdminLayout() {
  const { me, logout } = useAuth()
  const navigate = useNavigate()
  if (!me) return null
  return (
    <div className="admin-shell">
      <aside className="admin-side">
        <NavLink to="/admin" end className="brand">
          Funding<span>Intelligence</span>
        </NavLink>
        <span className="admin-badge">Superadministração</span>
        <nav className="admin-nav" aria-label="Superadministração">
          {LINKS.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/admin'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="admin-side-foot">
          <span className="muted small">{me.user.email}</span>
          {me.memberships.length > 0 && (
            <NavLink to="/" className="btn-ghost">
              Abrir a aplicação
            </NavLink>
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
      </aside>
      <main className="admin-main">
        <Outlet />
      </main>
    </div>
  )
}
