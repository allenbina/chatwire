import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { clearCsrfToken } from '../api'
import { installCsrfFetch } from './csrfFetch'

const original = window.fetch
let tokens: string[]
let server: ReturnType<typeof vi.fn>

const writes = () => server.mock.calls.filter(([, init]) => init?.method)
const tokenOf = (call: unknown[]) => new Headers((call[1] as RequestInit).headers).get('X-CSRF-Token')

describe('installCsrfFetch', () => {
  beforeEach(() => {
    clearCsrfToken()
    tokens = ['old', 'new']
    server = vi.fn(async (url: string, init?: RequestInit) => {
      if (url === '/api/ui/auth/csrf-token') return Response.json({ token: tokens.shift() })
      if (init && new Headers(init.headers).get('X-CSRF-Token') === 'expired')
        return Response.json({ detail: 'Invalid or missing CSRF token.' }, { status: 403 })
      return Response.json({ ok: true })
    })
    window.fetch = server as unknown as typeof fetch
    installCsrfFetch()
  })
  afterEach(() => {
    window.fetch = original
  })

  it('adds the token to writes and keeps the body and headers', async () => {
    const body = new FormData()
    await fetch('/api/settings/x', { method: 'POST', body, headers: { 'X-Other': '1' } })
    const [call] = writes()
    expect(tokenOf(call)).toBe('old')
    expect(call[1].body).toBe(body)
    expect(new Headers(call[1].headers).get('X-Other')).toBe('1')
  })

  it('fetches a new token once when the old one is refused', async () => {
    tokens = ['expired', 'new']
    const res = await fetch('/api/settings/x', { method: 'DELETE' })
    expect(res.ok).toBe(true)
    expect(writes().map(tokenOf)).toEqual(['expired', 'new'])
  })

  it('leaves reads, other sites and other paths alone', async () => {
    await fetch('/api/ui/settings')
    await fetch('https://example.com/api/x', { method: 'POST' })
    await fetch('/push/subscribe', { method: 'POST' })
    expect(server).toHaveBeenCalledTimes(3)
    expect(writes().map(tokenOf)).toEqual([null, null])
  })
})
