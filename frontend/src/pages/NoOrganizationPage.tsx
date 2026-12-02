import { useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { ErrorBox } from '../components/ui'

/** Shown to a logged-in user with no organization (e.g. removed from their only one). */
export function NoOrganizationPage() {
  const { refresh, logout } = useAuth()
  const [error, setError] = useState<string | null>(null)
  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const name = new FormData(e.currentTarget).get('name')
    try {
      await api('/organizations', { method: 'POST', body: { name } })
      await refresh()
    } catch (err) {
      setError((err as Error).message)
    }
  }
  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <h1>Ainda não pertence a nenhuma organização</h1>
        <p className="muted">
          Crie uma organização ou peça a um administrador que o convide.
        </p>
        <form className="form" onSubmit={onSubmit}>
          <label>
            Nome da organização
            <input name="name" required minLength={2} />
          </label>
          <ErrorBox message={error} />
          <button className="btn">Criar organização</button>
        </form>
        <button className="btn-ghost" onClick={logout}>
          Sair
        </button>
      </div>
    </div>
  )
}
