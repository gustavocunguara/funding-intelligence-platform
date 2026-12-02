import { vi } from 'vitest'

type Handler = (init: RequestInit | undefined) => unknown
export type Routes = Record<string, Handler | unknown>

/** Mock global fetch: keys are "METHOD /api/path" (query string ignored). */
export function mockApi(routes: Routes) {
  const calls: { key: string; init?: RequestInit }[] = []
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), 'http://localhost')
    const key = `${init?.method ?? 'GET'} ${url.pathname}`
    calls.push({ key, init })
    if (!(key in routes)) {
      return new Response(JSON.stringify({ detail: 'not mocked' }), {
        status: 401,
      })
    }
    const r = routes[key]
    const body = typeof r === 'function' ? (r as Handler)(init) : r
    if (body instanceof Response) return body
    return new Response(JSON.stringify(body), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fn)
  return calls
}
