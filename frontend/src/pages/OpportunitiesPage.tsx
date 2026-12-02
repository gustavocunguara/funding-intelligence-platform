import { useState } from 'react'
import { useAuth } from '../lib/auth'
import type { OpportunityWithMatch } from '../lib/types'
import { useApi } from '../lib/useApi'
import { ErrorBox, Loading, OpportunityCard } from '../components/ui'

const PAGE = 20

export function OpportunitiesPage() {
  const { taxonomy } = useAuth()
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const [sector, setSector] = useState('')
  const [fundingType, setFundingType] = useState('')
  const [eligibleOnly, setEligibleOnly] = useState(true)
  const [sort, setSort] = useState<'score' | 'deadline'>('score')
  const [offset, setOffset] = useState(0)

  const params = new URLSearchParams({
    eligible_only: String(eligibleOnly),
    sort,
    limit: String(PAGE),
    offset: String(offset),
  })
  if (query) params.set('q', query)
  if (sector) params.set('sector', sector)
  if (fundingType) params.set('funding_type', fundingType)
  const { data, error, loading } = useApi<{
    total: number
    items: OpportunityWithMatch[]
  }>(`/opportunities?${params}`)

  return (
    <div className="stack">
      <h1>Oportunidades</h1>
      <form
        className="filters"
        onSubmit={(e) => {
          e.preventDefault()
          setOffset(0)
          setQuery(q)
        }}
      >
        <input
          type="search"
          placeholder="Pesquisar título, financiador…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          aria-label="Pesquisar"
        />
        <select
          value={sector}
          onChange={(e) => {
            setOffset(0)
            setSector(e.target.value)
          }}
          aria-label="Sector"
        >
          <option value="">Todos os sectores</option>
          {taxonomy &&
            Object.entries(taxonomy.sectors).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
        </select>
        <select
          value={fundingType}
          onChange={(e) => {
            setOffset(0)
            setFundingType(e.target.value)
          }}
          aria-label="Tipo de financiamento"
        >
          <option value="">Todos os tipos</option>
          {taxonomy &&
            Object.entries(taxonomy.funding_types).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
        </select>
        <select
          value={sort}
          onChange={(e) => setSort(e.target.value as 'score' | 'deadline')}
          aria-label="Ordenar"
        >
          <option value="score">Mais adequadas</option>
          <option value="deadline">Prazo mais próximo</option>
        </select>
        <label className="check">
          <input
            type="checkbox"
            checked={eligibleOnly}
            onChange={(e) => {
              setOffset(0)
              setEligibleOnly(e.target.checked)
            }}
          />
          Só elegíveis
        </label>
        <button className="btn">Pesquisar</button>
      </form>
      <ErrorBox message={error} />
      {loading && !data ? (
        <Loading />
      ) : data && data.items.length === 0 ? (
        <p className="muted">
          Nenhuma oportunidade encontrada com estes filtros.
        </p>
      ) : (
        data && (
          <>
            <p className="muted">{data.total} resultado(s)</p>
            <div className="list">
              {data.items.map((i) => (
                <OpportunityCard key={i.opportunity.id} item={i} />
              ))}
            </div>
            <div className="pager">
              <button
                className="btn-ghost"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE))}
              >
                Anterior
              </button>
              <button
                className="btn-ghost"
                disabled={offset + PAGE >= data.total}
                onClick={() => setOffset(offset + PAGE)}
              >
                Seguinte
              </button>
            </div>
          </>
        )
      )}
    </div>
  )
}
