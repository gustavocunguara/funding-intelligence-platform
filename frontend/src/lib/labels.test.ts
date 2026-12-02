import { formatAmount } from './labels'

describe('formatAmount', () => {
  it('formats ranges and open bounds', () => {
    expect(formatAmount(null, null, 'USD')).toBe('Montante não indicado')
    expect(formatAmount(null, 50000, 'USD')).toMatch(/^até 50\D?000 USD$/)
    expect(formatAmount(100, 50000, 'MZN')).toMatch(/^100 – 50\D?000 MZN$/)
  })
})
