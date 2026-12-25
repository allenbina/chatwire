import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { toast } from 'sonner'
import { PushAlertsControl } from './PushAlertsControl'
import { savePushSubscription, sendTestPush } from '../api'
import { currentSubscription, disablePush, enablePush, pushSupport } from '../lib/push'

vi.mock('../api', () => ({ savePushSubscription: vi.fn(), sendTestPush: vi.fn() }))
vi.mock('../lib/push', () => ({
  currentSubscription: vi.fn(),
  disablePush: vi.fn(),
  enablePush: vi.fn(),
  pushSupport: vi.fn(),
}))
vi.mock('sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }))

const SUB = { endpoint: 'https://push.example/a', toJSON: () => ({}) } as unknown as PushSubscription

function renderControl() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={qc}>
      <PushAlertsControl />
    </QueryClientProvider>,
  )
}

describe('PushAlertsControl', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(pushSupport).mockReturnValue('ok')
    vi.mocked(currentSubscription).mockResolvedValue(null)
    vi.mocked(savePushSubscription).mockResolvedValue()
  })

  it.each([
    ['needs-https', /https:\/\//],
    ['needs-home-screen', /add to home screen/i],
    ['unsupported', /does not support/i],
  ] as const)('explains %s and offers no button', (state, text) => {
    vi.mocked(pushSupport).mockReturnValue(state)
    renderControl()
    expect(screen.getByText(text)).toBeInTheDocument()
    expect(screen.queryByRole('button')).toBeNull()
  })

  it('turns alerts on, then sends a test and turns them off', async () => {
    vi.mocked(enablePush).mockImplementation(async () => {
      vi.mocked(currentSubscription).mockResolvedValue(SUB)
      return SUB
    })
    vi.mocked(disablePush).mockImplementation(async () => {
      vi.mocked(currentSubscription).mockResolvedValue(null)
    })
    renderControl()
    const on = await screen.findByRole('button', { name: 'Turn on alerts' })
    await waitFor(() => expect(on).toBeEnabled())
    await userEvent.click(on)
    await userEvent.click(await screen.findByRole('button', { name: 'Send test alert' }))
    expect(vi.mocked(sendTestPush).mock.calls[0][0]).toBe(SUB.endpoint)
    await userEvent.click(screen.getByRole('button', { name: 'Turn off alerts' }))
    expect(await screen.findByRole('button', { name: 'Turn on alerts' })).toBeInTheDocument()
  })

  it('shows why alerts could not be turned on', async () => {
    vi.mocked(enablePush).mockRejectedValue(new Error('Alerts are blocked'))
    renderControl()
    const on = await screen.findByRole('button', { name: 'Turn on alerts' })
    await waitFor(() => expect(on).toBeEnabled())
    await userEvent.click(on)
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Alerts are blocked'))
  })
})
