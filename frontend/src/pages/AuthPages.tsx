import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { Me } from '../lib/types'
import { ErrorBox } from '../components/ui'

function AuthFrame({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <div className="brand brand-lg">
          Funding<span>Intelligence</span>
        </div>
        <h1>{title}</h1>
        {children}
      </div>
    </div>
  )
}

export function LoginPage() {
  const { setMe } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    setBusy(true)
    setError(null)
    try {
      const me = await api<Me>('/auth/login', {
        method: 'POST',
        body: { email: f.get('email'), password: f.get('password') },
      })
      setMe(me)
      navigate('/')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Entrar">
      <form onSubmit={onSubmit} className="form">
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Palavra-passe
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />
        </label>
        <ErrorBox message={error} />
        <button className="btn" disabled={busy}>
          {busy ? 'A entrar…' : 'Entrar'}
        </button>
      </form>
      <p className="muted">
        Ainda não tem conta? <Link to="/register">Criar conta</Link>
      </p>
    </AuthFrame>
  )
}

export function RegisterPage() {
  const { setMe } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [invited, setInvited] = useState(false)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    setBusy(true)
    setError(null)
    try {
      const me = await api<Me>('/auth/register', {
        method: 'POST',
        body: {
          full_name: f.get('full_name'),
          email: f.get('email'),
          password: f.get('password'),
          organization_name: invited ? null : f.get('organization_name'),
        },
      })
      setMe(me)
      navigate(invited ? '/' : '/organization?welcome=1')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Criar conta">
      <form onSubmit={onSubmit} className="form">
        <label>
          Nome completo
          <input name="full_name" autoComplete="name" required minLength={2} />
        </label>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Palavra-passe <span className="muted">(mínimo 10 caracteres)</span>
          <input
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={10}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={invited}
            onChange={(e) => setInvited(e.target.checked)}
          />
          Fui convidado para uma organização existente
        </label>
        {!invited && (
          <label>
            Nome da organização
            <input name="organization_name" required minLength={2} />
          </label>
        )}
        <ErrorBox message={error} />
        <button className="btn" disabled={busy}>
          {busy ? 'A criar…' : 'Criar conta'}
        </button>
      </form>
      <p className="muted">
        Já tem conta? <Link to="/login">Entrar</Link>
      </p>
    </AuthFrame>
  )
}
