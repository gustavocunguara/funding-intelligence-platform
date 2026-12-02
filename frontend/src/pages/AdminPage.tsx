import { useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatDate } from '../lib/labels'
import type { Opportunity } from '../lib/types'
import { useApi } from '../lib/useApi'
import { ErrorBox, Loading } from '../components/ui'

const splitList = (v: FormDataEntryValue | null) =>
  String(v ?? '')
    .split(/[;,]/)
    .map((s) => s.trim())
    .filter(Boolean)

function OpportunityForm({
  initial,
  onDone,
}: {
  initial: Opportunity | null
  onDone: () => void
}) {
  const { taxonomy } = useAuth()
  const [sectors, setSectors] = useState<string[]>(initial?.sectors ?? [])
  const [types, setTypes] = useState<string[]>(
    initial?.eligible_org_types ?? [],
  )
  const [error, setError] = useState<string | null>(null)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    const num = (k: string) => (f.get(k) ? Number(f.get(k)) : null)
    const body = {
      title: f.get('title'),
      funder: f.get('funder'),
      summary: f.get('summary'),
      description: f.get('description'),
      url: f.get('url') || null,
      funding_type: f.get('funding_type'),
      countries: splitList(f.get('countries')).map((c) => c.toUpperCase()),
      sectors,
      eligible_org_types: types,
      amount_min: num('amount_min'),
      amount_max: num('amount_max'),
      currency: String(f.get('currency') || 'USD').toUpperCase(),
      deadline: f.get('deadline') || null,
      is_published: f.get('is_published') === 'on',
      source: f.get('source') || null,
    }
    setError(null)
    try {
      await api(
        initial ? `/admin/opportunities/${initial.id}` : '/admin/opportunities',
        {
          method: initial ? 'PATCH' : 'POST',
          body,
        },
      )
      onDone()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const toggle = (
    list: string[],
    set: (v: string[]) => void,
    k: string,
    on: boolean,
  ) => set(on ? [...list, k] : list.filter((x) => x !== k))

  return (
    <form className="form card" onSubmit={onSubmit}>
      <h2>{initial ? 'Editar oportunidade' : 'Nova oportunidade'}</h2>
      <label>
        Título
        <input
          name="title"
          defaultValue={initial?.title}
          required
          minLength={3}
        />
      </label>
      <div className="grid2">
        <label>
          Financiador
          <input
            name="funder"
            defaultValue={initial?.funder}
            required
            minLength={2}
          />
        </label>
        <label>
          Tipo
          <select
            name="funding_type"
            defaultValue={initial?.funding_type ?? 'grant'}
          >
            {taxonomy &&
              Object.entries(taxonomy.funding_types).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </select>
        </label>
      </div>
      <label>
        Resumo
        <textarea
          name="summary"
          rows={2}
          maxLength={1000}
          defaultValue={initial?.summary}
        />
      </label>
      <label>
        Descrição completa / requisitos
        <textarea
          name="description"
          rows={6}
          defaultValue={initial?.description}
        />
      </label>
      <div className="grid2">
        <label>
          Link do edital
          <input name="url" type="url" defaultValue={initial?.url ?? ''} />
        </label>
        <label>
          Prazo (vazio = contínuo)
          <input
            name="deadline"
            type="date"
            defaultValue={initial?.deadline ?? ''}
          />
        </label>
        <label>
          Montante mínimo
          <input
            name="amount_min"
            type="number"
            min={0}
            defaultValue={initial?.amount_min ?? ''}
          />
        </label>
        <label>
          Montante máximo
          <input
            name="amount_max"
            type="number"
            min={0}
            defaultValue={initial?.amount_max ?? ''}
          />
        </label>
        <label>
          Moeda
          <input
            name="currency"
            defaultValue={initial?.currency ?? 'USD'}
            maxLength={3}
          />
        </label>
        <label>
          Países (ISO, separados por ;) — vazio = todos
          <input
            name="countries"
            defaultValue={initial?.countries.join(';')}
            placeholder="MZ;AO"
          />
        </label>
      </div>
      <div>
        <span className="label">Sectores (vazio = todos)</span>
        <div className="chips">
          {taxonomy &&
            Object.entries(taxonomy.sectors).map(([k, v]) => (
              <label
                key={k}
                className={sectors.includes(k) ? 'chip on' : 'chip'}
              >
                <input
                  type="checkbox"
                  checked={sectors.includes(k)}
                  onChange={(e) =>
                    toggle(sectors, setSectors, k, e.target.checked)
                  }
                />
                {v}
              </label>
            ))}
        </div>
      </div>
      <div>
        <span className="label">
          Tipos de organização elegíveis (vazio = todos)
        </span>
        <div className="chips">
          {taxonomy &&
            Object.entries(taxonomy.org_types).map(([k, v]) => (
              <label key={k} className={types.includes(k) ? 'chip on' : 'chip'}>
                <input
                  type="checkbox"
                  checked={types.includes(k)}
                  onChange={(e) => toggle(types, setTypes, k, e.target.checked)}
                />
                {v}
              </label>
            ))}
        </div>
      </div>
      <div className="grid2">
        <label>
          Fonte
          <input name="source" defaultValue={initial?.source ?? ''} />
        </label>
        <label className="check">
          <input
            name="is_published"
            type="checkbox"
            defaultChecked={initial?.is_published ?? true}
          />
          Publicada (visível às organizações)
        </label>
      </div>
      <ErrorBox message={error} />
      <div className="row">
        <button className="btn">Guardar</button>
        <button type="button" className="btn-ghost" onClick={onDone}>
          Cancelar
        </button>
      </div>
    </form>
  )
}

function CsvImport({ onDone }: { onDone: () => void }) {
  const [result, setResult] = useState<{
    created: number
    errors: string[]
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  return (
    <section className="card">
      <h2>Importar CSV</h2>
      <p className="muted small">
        Colunas: title, funder, summary, description, url, funding_type,
        countries, sectors, eligible_org_types, amount_min, amount_max,
        currency, deadline (AAAA-MM-DD), source. Listas separadas por “;”.
        Ficheiro UTF-8, máx. 5 MB.
      </p>
      <form
        className="row"
        onSubmit={async (e) => {
          e.preventDefault()
          setError(null)
          const form = new FormData(e.currentTarget)
          try {
            setResult(
              await api('/admin/opportunities-import', {
                method: 'POST',
                form,
              }),
            )
            onDone()
          } catch (err) {
            setError((err as Error).message)
          }
        }}
      >
        <input
          name="file"
          type="file"
          accept=".csv,text/csv"
          required
          aria-label="Ficheiro CSV"
        />
        <button className="btn">Importar</button>
      </form>
      <ErrorBox message={error} />
      {result && (
        <div>
          <p>{result.created} oportunidade(s) importada(s).</p>
          {result.errors.length > 0 && (
            <ul className="small">
              {result.errors.map((e) => (
                <li key={e}>{e}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  )
}

export function AdminPage() {
  const stats = useApi<Record<string, number>>('/admin/stats')
  const list = useApi<Opportunity[]>('/admin/opportunities')
  const [editing, setEditing] = useState<Opportunity | 'new' | null>(null)
  const done = () => {
    setEditing(null)
    list.reload()
    stats.reload()
  }

  return (
    <div className="stack">
      <h1>Administração da plataforma</h1>
      {stats.data && (
        <div className="stats">
          {[
            ['users', 'Utilizadores'],
            ['organizations', 'Organizações'],
            ['opportunities', 'Oportunidades'],
            ['trackings', 'Itens em pipelines'],
          ].map(([k, l]) => (
            <div key={k} className="stat">
              <span className="stat-value">{stats.data?.[k] ?? 0}</span>
              <span className="stat-label">{l}</span>
            </div>
          ))}
        </div>
      )}
      {editing ? (
        <OpportunityForm
          initial={editing === 'new' ? null : editing}
          onDone={done}
        />
      ) : (
        <>
          <div className="row">
            <button className="btn" onClick={() => setEditing('new')}>
              Nova oportunidade
            </button>
          </div>
          <CsvImport onDone={done} />
          <section className="card">
            <h2>Catálogo</h2>
            {list.loading && <Loading />}
            <ErrorBox message={list.error} />
            <table className="table">
              <thead>
                <tr>
                  <th>Título</th>
                  <th>Prazo</th>
                  <th>Estado</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {list.data?.map((o) => (
                  <tr key={o.id}>
                    <td>
                      {o.title}
                      <div className="muted small">{o.funder}</div>
                    </td>
                    <td>{formatDate(o.deadline)}</td>
                    <td>{o.is_published ? 'Publicada' : 'Rascunho'}</td>
                    <td className="right">
                      <button
                        className="btn-ghost"
                        onClick={() => setEditing(o)}
                      >
                        Editar
                      </button>
                      <button
                        className="btn-ghost"
                        onClick={async () => {
                          if (!confirm(`Apagar "${o.title}"?`)) return
                          await api(`/admin/opportunities/${o.id}`, {
                            method: 'DELETE',
                          })
                          done()
                        }}
                      >
                        Apagar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  )
}
