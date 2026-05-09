import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders the app title', () => {
    render(<App />)
    expect(screen.getByText('Chatwire')).toBeInTheDocument()
  })

  it('renders the scaffold description', () => {
    render(<App />)
    expect(screen.getByText(/React \+ Vite \+ TypeScript scaffold/)).toBeInTheDocument()
  })
})
