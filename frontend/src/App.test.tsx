import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach } from 'vitest'
import App from './App'
import { mockApi } from './test/mockApi'

const taxonomy = {
  sectors: { health: 'Saúde', education: 'Educação' },
  org_types: { ngo: 'ONG' },
  funding_types: { grant: 'Subvenção' },
}
const me = {
  user: { id: 'u1', email: 'a@x.org', full_name: 'Ana', is_superuser: false },
  memberships: [
    {
      organization_id: 'org-1',
      organization_name: 'Associação Alfa',
      role: 'owner',
    },
  ],
}
const opp = {
  id: 'op1',
  title: 'Fundo Saúde Comunitária',
  funder: 'Doador X',
  summary: 'Apoio a projectos de saúde',
  description: '',
  url: null,
  funding_type: 'grant',
  countries: ['MZ'],
  sectors: ['health'],
  eligible_org_types: [],
  amount_min: null,
  amount_max: 50000,
  currency: 'USD',
  deadline: null,
  is_published: true,
  source: null,
  created_at: '2026-12-01T00:00:00Z',
}
const dashboard = {
  profile_complete: false,
  open_opportunities: 1,
  eligible_opportunities: 1,
  closing_soon: [],
  top_matches: [
    {
      opportunity: opp,
      match: { score: 85, eligible: true, reasons: [], warnings: [] },
      tracking: null,
    },
  ],
  pipeline_counts: {},
}

afterEach(() => {
  window.history.pushState({}, '', '/')
})

describe('App', () => {
  it('redirects anonymous users to login and logs in', async () => {
    let loggedIn = false
    mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': () =>
        loggedIn ? me : new Response('{"detail":"x"}', { status: 401 }),
      'POST /api/auth/login': () => {
        loggedIn = true
        return me
      },
      'GET /api/dashboard': dashboard,
    })
    render(<App />)
    expect(
      await screen.findByRole('heading', { name: 'Entrar' }),
    ).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Email'), 'a@x.org')
    await userEvent.type(
      screen.getByLabelText('Palavra-passe'),
      'senha-segura-123',
    )
    await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
    expect(
      await screen.findByText('Fundo Saúde Comunitária'),
    ).toBeInTheDocument()
  })

  it('shows dashboard with profile notice and sends the tenant header', async () => {
    const calls = mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': me,
      'GET /api/dashboard': dashboard,
    })
    render(<App />)
    expect(
      await screen.findByRole('heading', { name: 'Associação Alfa' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Complete o/)).toBeInTheDocument()
    expect(screen.getByText('85')).toBeInTheDocument()
    await waitFor(() => {
      const dash = calls.find((c) => c.key === 'GET /api/dashboard')
      expect(
        (dash?.init?.headers as Record<string, string>)['X-Organization-Id'],
      ).toBe('org-1')
    })
  })

  it('hides the admin link for non-superusers', async () => {
    mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': me,
      'GET /api/dashboard': dashboard,
    })
    render(<App />)
    await screen.findByRole('heading', { name: 'Associação Alfa' })
    expect(
      screen.queryByRole('link', { name: 'Admin' }),
    ).not.toBeInTheDocument()
  })
})
