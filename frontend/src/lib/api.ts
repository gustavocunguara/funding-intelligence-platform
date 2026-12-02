export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

let currentOrgId: string | null = null
export function setApiOrganization(id: string | null) {
  currentOrgId = id
}

function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const d = (body as { detail: unknown }).detail
    if (typeof d === 'string') return d
    if (Array.isArray(d))
      return d
        .map((e: { msg?: string; loc?: unknown[] }) =>
          [e.loc?.slice(1).join('.'), e.msg].filter(Boolean).join(': '),
        )
        .join('; ')
  }
  return fallback
}

export async function api<T>(
  path: string,
  options: { method?: string; body?: unknown; form?: FormData } = {},
): Promise<T> {
  const headers: Record<string, string> = {}
  if (currentOrgId) headers['X-Organization-Id'] = currentOrgId
  let body: BodyInit | undefined
  if (options.form) body = options.form
  else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  const res = await fetch(`/api${path}`, {
    method: options.method ?? 'GET',
    headers,
    body,
    credentials: 'same-origin',
  })
  if (res.status === 204) return undefined as T
  const data: unknown = await res.json().catch(() => null)
  if (!res.ok)
    throw new ApiError(res.status, errorMessage(data, `Erro ${res.status}`))
  return data as T
}
