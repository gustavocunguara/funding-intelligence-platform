import { render, screen } from '@testing-library/react'
import App from './App'

describe('App', () => {
  it('renders the platform name', () => {
    render(<App />)
    expect(
      screen.getByRole('heading', { name: 'Funding Intelligence Platform' }),
    ).toBeInTheDocument()
  })
})
