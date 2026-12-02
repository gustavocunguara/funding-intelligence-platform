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
import { AdminPage } from './pages/AdminPage'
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
  if (!current) return <NoOrganizationPage />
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
  const { me } = useAuth()
  return (
    <Routes>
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
        {me?.user.is_superuser && (
          <Route path="admin" element={<AdminPage />} />
        )}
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
