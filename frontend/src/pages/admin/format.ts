export function formatDateTime(iso: string | null, empty = 'Nunca'): string {
  if (!iso) return empty
  return new Date(iso).toLocaleString('pt-PT', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export const formatNumber = (n: number) => n.toLocaleString('pt-PT')
