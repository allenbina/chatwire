/**
 * Vitest unit tests for PasswordSection (exported from SettingsPage).
 *
 * PasswordSection uses react-query (useQuery + fetch) so it needs a
 * QueryClientProvider. It does NOT need Layout, Router, or any other
 * heavy context.
 *
 * Note: The labels in PasswordSection are not associated to inputs via
 * htmlFor/id, so we select inputs by autocomplete attribute or DOM order.
 *
 * Covers:
 *   - auth_enabled: false → "Set password" button, no current-password field
 *   - auth_enabled: true  → "Change password" + "Remove password" buttons,
 *                           current-password field present
 *   - mismatch: shows "Passwords do not match." without a network call
 *   - success (set):  shows "Password set." flash
 *   - success (change): shows "Password changed." flash
 *   - API error: shows detail message from response
 *   - clear (remove) success: shows "Password removed. Auth is now disabled."
 *   - confirm dialog: cancel aborts the POST
 */
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { PasswordSection } from './SettingsPage'

// ---------------------------------------------------------------------------
// Helper: wrap in QueryClientProvider with retry disabled
// ---------------------------------------------------------------------------

function renderPasswordSection(fetchImpl: typeof fetch) {
  vi.stubGlobal('fetch', fetchImpl)
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const utils = render(
    <QueryClientProvider client={qc}>
      <PasswordSection />
    </QueryClientProvider>,
  )
  return utils
}

/** Return a fake Response-shaped object for stubbing fetch. */
function jsonResponse(body: object, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }
}

/** Find all password inputs in the rendered DOM in DOM order. */
function passwordInputs(container: HTMLElement): HTMLInputElement[] {
  return Array.from(container.querySelectorAll('input[type="password"]'))
}

/** Find the single current-password input (autocomplete="current-password"). */
function currentPwInput(container: HTMLElement) {
  return container.querySelector<HTMLInputElement>('input[autocomplete="current-password"]')
}

// ---------------------------------------------------------------------------
// Setup
// ---------------------------------------------------------------------------

const user = userEvent.setup()

beforeEach(() => {
  vi.restoreAllMocks()
  // Suppress window.confirm (used by "Remove password") — default allow.
  vi.spyOn(window, 'confirm').mockReturnValue(true)
})

// ---------------------------------------------------------------------------
// auth_enabled: false — "Set password" mode
// ---------------------------------------------------------------------------

describe('PasswordSection — auth disabled (no password set)', () => {
  function mockFetch(postResponse = jsonResponse({})) {
    return vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url === '/api/ui/settings/password' && !init?.method) {
        return jsonResponse({ auth_enabled: false })
      }
      if (url === '/api/ui/settings/password') {
        return postResponse
      }
      return jsonResponse({}, 404)
    }) as unknown as typeof fetch
  }

  it('shows "Set password" button and no current-password field', async () => {
    const { container } = renderPasswordSection(mockFetch())
    expect(await screen.findByRole('button', { name: /set password/i })).toBeInTheDocument()
    expect(currentPwInput(container)).toBeNull()
    // Only two password inputs: new + confirm
    expect(passwordInputs(container)).toHaveLength(2)
  })

  it('shows "Passwords do not match." when new ≠ confirm, no POST made', async () => {
    const fetchMock = mockFetch()
    const { container } = renderPasswordSection(fetchMock)

    await screen.findByRole('button', { name: /set password/i })

    const [newInput, confirmInput] = passwordInputs(container)
    await user.type(newInput, 'abc123')
    await user.type(confirmInput, 'different')
    await user.click(screen.getByRole('button', { name: /set password/i }))

    expect(await screen.findByText('Passwords do not match.')).toBeInTheDocument()
    // Only the initial GET — no POST
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('shows "Password set." flash on successful submit', async () => {
    const { container } = renderPasswordSection(mockFetch(jsonResponse({ ok: true })))

    await screen.findByRole('button', { name: /set password/i })

    const [newInput, confirmInput] = passwordInputs(container)
    await user.type(newInput, 'newpass1')
    await user.type(confirmInput, 'newpass1')
    await user.click(screen.getByRole('button', { name: /set password/i }))

    expect(await screen.findByText('Password set.')).toBeInTheDocument()
  })

  it('shows API error detail on non-ok response', async () => {
    const { container } = renderPasswordSection(
      mockFetch(jsonResponse({ detail: 'Current password is wrong.' }, 400)),
    )

    await screen.findByRole('button', { name: /set password/i })

    const [newInput, confirmInput] = passwordInputs(container)
    await user.type(newInput, 'newpass1')
    await user.type(confirmInput, 'newpass1')
    await user.click(screen.getByRole('button', { name: /set password/i }))

    expect(await screen.findByText('Current password is wrong.')).toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// auth_enabled: true — "Change password" mode
// ---------------------------------------------------------------------------

describe('PasswordSection — auth enabled (password already set)', () => {
  function mockFetch(postResponse = jsonResponse({})) {
    return vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url === '/api/ui/settings/password' && !init?.method) {
        return jsonResponse({ auth_enabled: true })
      }
      if (url === '/api/ui/settings/password') {
        return postResponse
      }
      return jsonResponse({}, 404)
    }) as unknown as typeof fetch
  }

  it('shows "Change password" and "Remove password" buttons with 3 inputs', async () => {
    const { container } = renderPasswordSection(mockFetch())
    expect(await screen.findByRole('button', { name: /change password/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /remove password/i })).toBeInTheDocument()
    // current + new + confirm
    expect(passwordInputs(container)).toHaveLength(3)
    expect(currentPwInput(container)).not.toBeNull()
  })

  it('shows "Password changed." flash on successful change', async () => {
    const { container } = renderPasswordSection(mockFetch(jsonResponse({ ok: true })))

    await screen.findByRole('button', { name: /change password/i })

    const [currentInput, newInput, confirmInput] = passwordInputs(container)
    await user.type(currentInput, 'oldpass')
    await user.type(newInput, 'newpass1')
    await user.type(confirmInput, 'newpass1')
    await user.click(screen.getByRole('button', { name: /change password/i }))

    expect(await screen.findByText('Password changed.')).toBeInTheDocument()
  })

  it('shows "Password removed." flash when clearing the password', async () => {
    const { container } = renderPasswordSection(mockFetch(jsonResponse({ ok: true })))

    await screen.findByRole('button', { name: /remove password/i })

    await user.type(passwordInputs(container)[0], 'oldpass')
    await user.click(screen.getByRole('button', { name: /remove password/i }))

    expect(await screen.findByText(/password removed/i)).toBeInTheDocument()
  })

  it('shows API error detail on failed change', async () => {
    const { container } = renderPasswordSection(
      mockFetch(jsonResponse({ detail: 'Wrong current password.' }, 403)),
    )

    await screen.findByRole('button', { name: /change password/i })

    const [, newInput, confirmInput] = passwordInputs(container)
    await user.type(newInput, 'newpass1')
    await user.type(confirmInput, 'newpass1')
    await user.click(screen.getByRole('button', { name: /change password/i }))

    expect(await screen.findByText('Wrong current password.')).toBeInTheDocument()
  })

  it('shows "Passwords do not match." on mismatch without POSTing', async () => {
    const fetchMock = mockFetch()
    const { container } = renderPasswordSection(fetchMock)

    await screen.findByRole('button', { name: /change password/i })

    const [, newInput, confirmInput] = passwordInputs(container)
    await user.type(newInput, 'abc')
    await user.type(confirmInput, 'xyz')
    await user.click(screen.getByRole('button', { name: /change password/i }))

    expect(await screen.findByText('Passwords do not match.')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(1) // only the initial GET
  })
})

// ---------------------------------------------------------------------------
// "Remove password" — confirm dialog
// ---------------------------------------------------------------------------

describe('PasswordSection — remove password confirm dialog', () => {
  it('does NOT call the API when confirm returns false', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)

    const fetchMock = vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url === '/api/ui/settings/password' && !init?.method) {
        return jsonResponse({ auth_enabled: true })
      }
      return jsonResponse({}, 404)
    })
    renderPasswordSection(fetchMock as unknown as typeof fetch)

    await screen.findByRole('button', { name: /remove password/i })
    await user.click(screen.getByRole('button', { name: /remove password/i }))

    // Only the initial status GET — no POST should have been made.
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1))
  })
})
