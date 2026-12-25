import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ContactScopeControl } from './SettingsPage'
import { getContactScope, setContactScope } from '../api'

vi.mock('../api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../api')>()),
  getContactScope: vi.fn(),
  setContactScope: vi.fn(),
}))
vi.mock('sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }))

function renderControl() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={qc}>
      <ContactScopeControl />
    </QueryClientProvider>,
  )
  return screen.getByRole('combobox', { name: /who chatwire works with/i })
}

describe('ContactScopeControl', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(getContactScope).mockResolvedValue({ scope: 'approved' })
  })

  it('shows the saved scope', async () => {
    vi.mocked(getContactScope).mockResolvedValue({ scope: 'everyone' })
    const select = renderControl()
    await waitFor(() => expect(select).toHaveValue('everyone'))
  })

  it('saves a change', async () => {
    vi.mocked(setContactScope).mockImplementation(async () => {
      vi.mocked(getContactScope).mockResolvedValue({ scope: 'everyone' })
    })
    const select = renderControl()
    await waitFor(() => expect(select).toBeEnabled())
    await userEvent.selectOptions(select, 'everyone')
    expect(vi.mocked(setContactScope).mock.calls[0][0]).toBe('everyone')
    await waitFor(() => expect(select).toBeEnabled())
    expect(select).toHaveValue('everyone')
  })

  it('reports a failed save and goes back to the saved scope', async () => {
    vi.mocked(setContactScope).mockRejectedValue(new Error('nope'))
    const select = renderControl()
    await waitFor(() => expect(select).toBeEnabled())
    await userEvent.selectOptions(select, 'everyone')
    await waitFor(() => expect(toast.error).toHaveBeenCalled())
    await waitFor(() => expect(select).toHaveValue('approved'))
  })
})
