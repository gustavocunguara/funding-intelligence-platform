import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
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
  const [params] = useSearchParams()
  const invite = params.get('invite')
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
      if (invite) {
        try {
          setMe(
            await api<Me>('/auth/accept-invitation', {
              method: 'POST',
              body: { token: invite },
            }),
          )
        } catch (err) {
          // Signed in, but the invitation could not be used: stay and explain.
          setError((err as Error).message)
          return
        }
      }
      navigate('/')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Entrar">
      {invite && (
        <p className="muted">
          Entre com a conta do email convidado para aceitar o convite.
        </p>
      )}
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
        Ainda não tem conta?{' '}
        <Link
          to={
            invite
              ? `/register?invite=${encodeURIComponent(invite)}`
              : '/register'
          }
        >
          Criar conta
        </Link>
      </p>
    </AuthFrame>
  )
}

export function RegisterPage() {
  const { setMe } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [params] = useSearchParams()
  const invite = params.get('invite')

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
          organization_name: invite ? null : f.get('organization_name'),
          invitation_token: invite,
        },
      })
      setMe(me)
      navigate(invite ? '/' : '/organization?welcome=1')
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthFrame title="Criar conta">
      {invite && (
        <p className="muted">
          Foi convidado para uma organização. Use o email para onde o convite
          foi enviado.
        </p>
      )}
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
        {!invite && (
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
        Já tem conta?{' '}
        <Link
          to={invite ? `/login?invite=${encodeURIComponent(invite)}` : '/login'}
        >
          Entrar
        </Link>
      </p>
    </AuthFrame>
  )
}
