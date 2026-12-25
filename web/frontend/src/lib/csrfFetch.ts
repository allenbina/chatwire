import { clearCsrfToken, getCsrfToken } from '../api'

/**
 * Make every write to our own API carry the CSRF token.
 *
 * With a password set, the server refuses POST/PUT/DELETE requests to /api/
 * without it. Many screens call fetch() directly, so the token is added here
 * rather than relying on each call to remember it.
 */
export function installCsrfFetch(): void {
  const plainFetch = window.fetch.bind(window)

  window.fetch = async (input, init) => {
    const method = init?.method?.toUpperCase() ?? 'GET'
    const url = input instanceof Request ? null : new URL(input, window.location.origin)
    const headers = new Headers(init?.headers)
    const needsToken =
      ['POST', 'PUT', 'DELETE'].includes(method) &&
      url?.origin === window.location.origin &&
      url.pathname.startsWith('/api/') &&
      !headers.has('X-CSRF-Token')
    if (!needsToken) return plainFetch(input, init)

    const send = async () => {
      const token = await getCsrfToken().catch(() => '')
      const withToken = new Headers(headers)
      if (token) withToken.set('X-CSRF-Token', token)
      return plainFetch(input, { ...init, headers: withToken })
    }
    const res = await send()
    if (res.status !== 403 || !(await res.clone().text()).includes('CSRF')) return res
    // Tokens expire after an hour and when the server restarts.
    clearCsrfToken()
    return send()
  }
}
