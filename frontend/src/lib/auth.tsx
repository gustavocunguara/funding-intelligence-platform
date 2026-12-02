import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, setApiOrganization } from './api'
import type { Me, Membership, Taxonomy } from './types'

const ORG_KEY = 'fip.currentOrg'

interface AuthState {
  me: Me | null
  loading: boolean
  current: Membership | null
  taxonomy: Taxonomy | null
  setMe: (me: Me | null) => void
  selectOrg: (id: string) => void
  refresh: () => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

function readStoredOrg(): string | null {
  try {
    return localStorage.getItem(ORG_KEY)
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMeState] = useState<Me | null>(null)
  const [loading, setLoading] = useState(true)
  const [orgId, setOrgId] = useState<string | null>(readStoredOrg)
  const [taxonomy, setTaxonomy] = useState<Taxonomy | null>(null)

  const current = useMemo(() => {
    if (!me || me.memberships.length === 0) return null
    return (
      me.memberships.find((m) => m.organization_id === orgId) ??
      me.memberships[0]
    )
  }, [me, orgId])

  // Keep the API client header in sync during render so child effects see it immediately.
  setApiOrganization(current?.organization_id ?? null)

  const selectOrg = useCallback((id: string) => {
    setOrgId(id)
    try {
      localStorage.setItem(ORG_KEY, id)
    } catch {
      /* storage unavailable: selection lasts for this session only */
    }
  }, [])

  const refresh = useCallback(async () => {
    try {
      setMeState(await api<Me>('/auth/me'))
    } catch {
      setMeState(null)
    }
  }, [])

  useEffect(() => {
    let alive = true
    void Promise.all([
      api<Me>('/auth/me').catch(() => null),
      api<Taxonomy>('/taxonomy').catch(() => null),
    ]).then(([m, t]) => {
      if (!alive) return
      setMeState(m)
      setTaxonomy(t)
      setLoading(false)
    })
    return () => {
      alive = false
    }
  }, [])

  const logout = useCallback(async () => {
    await api('/auth/logout', { method: 'POST' }).catch(() => undefined)
    setMeState(null)
  }, [])

  const value: AuthState = {
    me,
    loading,
    current,
    taxonomy,
    setMe: setMeState,
    selectOrg,
    refresh,
    logout,
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
