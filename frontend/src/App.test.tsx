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
  it('shows the landing page to visitors and leads to login', async () => {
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
      await screen.findByRole('heading', {
        name: /O financiamento certo para a sua organização/,
      }),
    ).toBeInTheDocument()
    await userEvent.click(screen.getAllByRole('link', { name: 'Entrar' })[0])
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
      screen.queryByRole('link', { name: 'Superadmin' }),
    ).not.toBeInTheDocument()
  })

  it('registers through an invitation link without creating an organization', async () => {
    let loggedIn = false
    const calls = mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': () =>
        loggedIn ? me : new Response('{"detail":"x"}', { status: 401 }),
      'POST /api/auth/register': () => {
        loggedIn = true
        return me
      },
      'GET /api/dashboard': dashboard,
    })
    window.history.pushState({}, '', '/register?invite=tok-123')
    render(<App />)
    expect(
      await screen.findByRole('heading', { name: 'Criar conta' }),
    ).toBeInTheDocument()
    expect(
      screen.queryByLabelText('Nome da organização'),
    ).not.toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Nome completo'), 'Ana Silva')
    await userEvent.type(screen.getByLabelText('Email'), 'a@x.org')
    await userEvent.type(
      screen.getByLabelText(/Palavra-passe/),
      'senha-segura-123',
    )
    await userEvent.click(screen.getByRole('button', { name: 'Criar conta' }))
    await screen.findByText('Fundo Saúde Comunitária')
    const reg = calls.find((c) => c.key === 'POST /api/auth/register')
    expect(JSON.parse(String(reg?.init?.body))).toMatchObject({
      invitation_token: 'tok-123',
      organization_name: null,
    })
  })

  it('still sends visitors of private pages to login', async () => {
    mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': new Response('{"detail":"x"}', { status: 401 }),
    })
    window.history.pushState({}, '', '/pipeline')
    render(<App />)
    expect(
      await screen.findByRole('heading', { name: 'Entrar' }),
    ).toBeInTheDocument()
  })

  it('sends a superuser without organization to the superadmin area', async () => {
    mockApi({
      'GET /api/taxonomy': taxonomy,
      'GET /api/auth/me': {
        user: { ...me.user, is_superuser: true },
        memberships: [],
      },
      'GET /api/admin/overview': {
        users: 12,
        active_users: 11,
        superusers: 1,
        organizations: 4,
        organizations_with_complete_profile: 2,
        opportunities: 8,
        open_opportunities: 7,
        trackings: 3,
        pipeline_by_status: { submitted: 1 },
        signups_last_7_days: 5,
        signups_last_30_days: 12,
        active_users_last_7_days: 6,
        ai_analyses_this_month: 0,
        ai_tokens_this_month: 0,
      },
      'GET /api/admin/audit': [],
    })
    render(<App />)
    expect(
      await screen.findByRole('heading', { name: 'Visão geral' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Utilizadores', { selector: '.stat-label' }),
    ).toBeInTheDocument()
    expect(screen.getByText('12')).toBeInTheDocument()
    expect(
      screen.queryByRole('link', { name: 'Abrir a aplicação' }),
    ).not.toBeInTheDocument()
  })
})
