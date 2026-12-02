import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom'
import { useState, type ReactNode } from 'react'
import { AuthProvider, useAuth } from './lib/auth'
import { Layout } from './components/Layout'
import { Loading } from './components/ui'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { DashboardPage } from './pages/DashboardPage'
import { OpportunitiesPage } from './pages/OpportunitiesPage'
import { OpportunityDetailPage } from './pages/OpportunityDetailPage'
import { PipelinePage } from './pages/PipelinePage'
import { OrganizationPage } from './pages/OrganizationPage'
import { AdminLayout } from './pages/admin/AdminLayout'
import { AdminOverviewPage } from './pages/admin/AdminOverviewPage'
import { AdminUsersPage } from './pages/admin/AdminUsersPage'
import {
  AdminOrganizationDetailPage,
  AdminOrganizationsPage,
} from './pages/admin/AdminOrganizationsPage'
import { AdminOpportunitiesPage } from './pages/admin/AdminOpportunitiesPage'
import { AdminAuditPage } from './pages/admin/AdminAuditPage'
import { NoOrganizationPage } from './pages/NoOrganizationPage'
import { LandingPage } from './pages/LandingPage'

function RequireAuth({ children }: { children: ReactNode }) {
  const { me, loading, current } = useAuth()
  const location = useLocation()
  if (loading) return <Loading />
  if (!me)
    return location.pathname === '/' ? (
      <LandingPage />
    ) : (
      <Navigate to="/login" replace state={{ from: location }} />
    )
  if (!current)
    return me.user.is_superuser ? (
      <Navigate to="/admin" replace />
    ) : (
      <NoOrganizationPage />
    )
  return children
}

/** Superadmin area: requires a superuser but NOT an organization. */
function RequireSuperuser({ children }: { children: ReactNode }) {
  const { me, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Loading />
  if (!me) return <Navigate to="/login" replace state={{ from: location }} />
  if (!me.user.is_superuser) return <Navigate to="/" replace />
  return children
}

/** Login/register pages. Only bounces users who were *already* signed in when they arrived;
 * after a successful submit the page itself decides where to go next. */
function PublicOnly({ children }: { children: ReactNode }) {
  const { me, loading } = useAuth()
  if (loading) return <Loading />
  return <ArrivalGate signedIn={me !== null}>{children}</ArrivalGate>
}

/** Captures the sign-in state at mount time only. */
function ArrivalGate({
  signedIn,
  children,
}: {
  signedIn: boolean
  children: ReactNode
}) {
  const [signedInOnArrival] = useState(signedIn)
  if (signedInOnArrival) return <Navigate to="/" replace />
  return children
}

export function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/admin"
        element={
          <RequireSuperuser>
            <AdminLayout />
          </RequireSuperuser>
        }
      >
        <Route index element={<AdminOverviewPage />} />
        <Route path="users" element={<AdminUsersPage />} />
        <Route path="organizations" element={<AdminOrganizationsPage />} />
        <Route
          path="organizations/:id"
          element={<AdminOrganizationDetailPage />}
        />
        <Route path="opportunities" element={<AdminOpportunitiesPage />} />
        <Route path="audit" element={<AdminAuditPage />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Route>
      <Route
        path="/login"
        element={
          <PublicOnly>
            <LoginPage />
          </PublicOnly>
        }
      />
      <Route
        path="/register"
        element={
          <PublicOnly>
            <RegisterPage />
          </PublicOnly>
        }
      />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="opportunities" element={<OpportunitiesPage />} />
        <Route path="opportunities/:id" element={<OpportunityDetailPage />} />
        <Route path="pipeline" element={<PipelinePage />} />
        <Route path="organization" element={<OrganizationPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  )
}
