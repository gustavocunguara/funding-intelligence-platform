import type { TrackingStatus } from './types'

export const STATUS_LABELS: Record<TrackingStatus, string> = {
  interested: 'Interessado',
  preparing: 'A preparar',
  submitted: 'Submetido',
  won: 'Ganho',
  lost: 'Não aprovado',
  discarded: 'Descartado',
}

export const ROLE_LABELS = {
  owner: 'Dono',
  admin: 'Administrador',
  member: 'Membro',
}

export const FIT_LABELS = { alta: 'Alta', media: 'Média', baixa: 'Baixa' }

export function formatAmount(
  min: number | null,
  max: number | null,
  currency: string,
): string {
  const f = (n: number) => new Intl.NumberFormat('pt-PT').format(n)
  if (min && max) return `${f(min)} – ${f(max)} ${currency}`
  if (max) return `até ${f(max)} ${currency}`
  if (min) return `desde ${f(min)} ${currency}`
  return 'Montante não indicado'
}

export function formatDate(iso: string | null): string {
  if (!iso) return 'Contínuo'
  return new Date(
    iso + (iso.length === 10 ? 'T00:00:00' : ''),
  ).toLocaleDateString('pt-PT', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

export function daysUntil(iso: string | null): number | null {
  if (!iso) return null
  const ms =
    new Date(iso + 'T00:00:00').getTime() - new Date().setHours(0, 0, 0, 0)
  return Math.round(ms / 86_400_000)
}
