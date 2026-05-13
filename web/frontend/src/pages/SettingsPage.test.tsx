/**
 * SettingsPage.test.tsx — Phase 86
 *
 * Tests cover:
 *   - _formToApiRule  (pure function — no mocks needed)
 *   - _apiRuleToForm  (pure function — no mocks needed)
 *   - AccentColorPicker (UI component — React state only)
 *   - PasswordSection  (UI component — fetch + react-query)
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

// ---------------------------------------------------------------------------
// Mocks required so the module can be imported without side-effects
// ---------------------------------------------------------------------------
vi.mock('sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }))
vi.mock('../components/Layout', () => ({
  Layout: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}))
vi.mock('../hooks/usePinnedSettings', () => ({
  usePinnedSettings: () => ({ isPinned: () => false, togglePin: vi.fn() }),
  PINNABLE_LABELS: {},
}))
vi.mock('../hooks/useTheme', () => ({
  useTheme: () => ({}),
  applyThemeOverride: vi.fn(),
  applyThemePackCss: vi.fn(),
  restoreThemeOverride: vi.fn(),
}))
vi.mock('../hooks/useSounds', () => ({
  configureSounds: vi.fn(),
  SoundMode: {},
}))
vi.mock('../plugins/SlotRenderer', () => ({ SlotRenderer: () => null }))
vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
  useLocation: () => ({ hash: '', pathname: '/settings' }),
}))

import { toast } from 'sonner'
import {
  AccentColorPicker,
  PasswordSection,
  _formToApiRule,
  _apiRuleToForm,
} from './SettingsPage'

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeQC() {
  return new QueryClient({ defaultOptions: { queries: { retry: false } } })
}

function renderWithQC(ui: React.ReactElement, qc = makeQC()) {
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>)
}

/** Minimal valid form for _formToApiRule */
const BASE_FORM = {
  name: 'test-rule',
  dslMode: false,
  dslExpr: '',
  triggerType: 'text_contains' as const,
  pattern: 'hello',
  cron: '',
  fromHandles: '',
  notFromHandles: '',
  toHandles: '',
  notToHandles: '',
  inGroup: 'any' as const,
  groupGuid: '',
  actions: [{ type: 'reply' as const, text: 'Hi!', url: '', method: 'POST', headers: '', level: 'info', message: '' }],
  stopOnMatch: false,
}

// ===========================================================================
// _formToApiRule
// ===========================================================================
describe('_formToApiRule', () => {
  it('produces reply action', () => {
    const r = _formToApiRule({ ...BASE_FORM })
    expect(r.actions).toEqual([{ type: 'reply', text: 'Hi!' }])
  })

  it('produces webhook action with defaults omitted', () => {
    const form = {
      ...BASE_FORM,
      actions: [{ type: 'webhook' as const, text: '', url: 'https://x.co', method: 'POST', headers: '', level: 'info', message: '' }],
    }
    const r = _formToApiRule(form)
    const act = (r.actions as Record<string, unknown>[])[0]
    expect(act.type).toBe('webhook')
    expect(act.url).toBe('https://x.co')
    // method 'POST' is default — should be omitted
    expect(act.method).toBeUndefined()
    // no headers provided — should be omitted
    expect(act.headers).toBeUndefined()
  })

  it('produces webhook action with non-default method + valid headers', () => {
    const form = {
      ...BASE_FORM,
      actions: [{ type: 'webhook' as const, text: '', url: 'https://x.co', method: 'GET', headers: '{"X-Key":"val"}', level: 'info', message: '' }],
    }
    const r = _formToApiRule(form)
    const act = (r.actions as Record<string, unknown>[])[0]
    expect(act.method).toBe('GET')
    expect(act.headers).toEqual({ 'X-Key': 'val' })
  })

  it('skips invalid JSON headers silently', () => {
    const form = {
      ...BASE_FORM,
      actions: [{ type: 'webhook' as const, text: '', url: 'u', method: 'GET', headers: 'not-json', level: 'info', message: '' }],
    }
    const r = _formToApiRule(form)
    const act = (r.actions as Record<string, unknown>[])[0]
    expect(act.headers).toBeUndefined()
  })

  it('produces log action; omits level when "info"', () => {
    const form = {
      ...BASE_FORM,
      actions: [{ type: 'log' as const, text: '', url: '', method: 'POST', headers: '', level: 'info', message: 'msg' }],
    }
    const r = _formToApiRule(form)
    const act = (r.actions as Record<string, unknown>[])[0]
    expect(act.type).toBe('log')
    expect(act.message).toBe('msg')
    expect(act.level).toBeUndefined()
  })

  it('includes level when not "info"', () => {
    const form = {
      ...BASE_FORM,
      actions: [{ type: 'log' as const, text: '', url: '', method: 'POST', headers: '', level: 'error', message: 'oops' }],
    }
    const r = _formToApiRule(form)
    const act = (r.actions as Record<string, unknown>[])[0]
    expect(act.level).toBe('error')
  })

  it('text_contains: includes pattern in trigger, no conditions when all empty', () => {
    const r = _formToApiRule({ ...BASE_FORM })
    const trigger = r.trigger as Record<string, unknown>
    expect(trigger.type).toBe('text_contains')
    expect(trigger.pattern).toBe('hello')
    expect(r.conditions).toBeUndefined()
  })

  it('always trigger: no pattern', () => {
    const r = _formToApiRule({ ...BASE_FORM, triggerType: 'always', pattern: '' })
    const trigger = r.trigger as Record<string, unknown>
    expect(trigger.type).toBe('always')
    expect(trigger.pattern).toBeUndefined()
  })

  it('schedule trigger: includes cron, no conditions', () => {
    const r = _formToApiRule({ ...BASE_FORM, triggerType: 'schedule', cron: '*/5 * * * *', pattern: '' })
    const trigger = r.trigger as Record<string, unknown>
    expect(trigger.type).toBe('schedule')
    expect(trigger.cron).toBe('*/5 * * * *')
    expect(r.conditions).toBeUndefined()
  })

  it('on_send trigger: uses toHandles/notToHandles', () => {
    const r = _formToApiRule({
      ...BASE_FORM,
      triggerType: 'on_send',
      pattern: '',
      toHandles: 'alice, bob',
      notToHandles: 'carol',
    })
    const conds = r.conditions as Record<string, unknown>
    expect(conds.to_handles).toEqual(['alice', 'bob'])
    expect(conds.not_to_handles).toEqual(['carol'])
  })

  it('fromHandles condition added when not on_send', () => {
    const r = _formToApiRule({ ...BASE_FORM, fromHandles: 'alice', notFromHandles: 'bob' })
    const conds = r.conditions as Record<string, unknown>
    expect(conds.from_handles).toEqual(['alice'])
    expect(conds.not_from_handles).toEqual(['bob'])
  })

  it('inGroup=group_only sets in_group: true', () => {
    const r = _formToApiRule({ ...BASE_FORM, inGroup: 'group_only' })
    const conds = r.conditions as Record<string, unknown>
    expect(conds.in_group).toBe(true)
  })

  it('inGroup=one_to_one sets in_group: false', () => {
    const r = _formToApiRule({ ...BASE_FORM, inGroup: 'one_to_one' })
    const conds = r.conditions as Record<string, unknown>
    expect(conds.in_group).toBe(false)
  })

  it('groupGuid added to conditions', () => {
    const r = _formToApiRule({ ...BASE_FORM, groupGuid: 'abc-123' })
    const conds = r.conditions as Record<string, unknown>
    expect(conds.group_guid).toBe('abc-123')
  })

  it('stopOnMatch adds stop_on_match: true', () => {
    const r = _formToApiRule({ ...BASE_FORM, stopOnMatch: true })
    expect(r.stop_on_match).toBe(true)
  })

  it('stopOnMatch=false omits stop_on_match', () => {
    const r = _formToApiRule({ ...BASE_FORM, stopOnMatch: false })
    expect(r.stop_on_match).toBeUndefined()
  })

  it('dslMode: produces dsl trigger with expr', () => {
    const r = _formToApiRule({ ...BASE_FORM, dslMode: true, dslExpr: 'msg.contains("x")' })
    const trigger = r.trigger as Record<string, unknown>
    expect(trigger.type).toBe('dsl')
    expect(trigger.expr).toBe('msg.contains("x")')
  })
})

// ===========================================================================
// _apiRuleToForm
// ===========================================================================
describe('_apiRuleToForm', () => {
  it('parses text_contains rule with reply action', () => {
    const form = _apiRuleToForm({
      name: 'my-rule',
      trigger: { type: 'text_contains', pattern: 'hi' },
      actions: [{ type: 'reply', text: 'Hello!' }],
    })
    expect(form.name).toBe('my-rule')
    expect(form.triggerType).toBe('text_contains')
    expect(form.pattern).toBe('hi')
    expect(form.actions[0].type).toBe('reply')
    expect(form.actions[0].text).toBe('Hello!')
    expect(form.dslMode).toBe(false)
  })

  it('parses schedule trigger', () => {
    const form = _apiRuleToForm({
      name: 'sched',
      trigger: { type: 'schedule', cron: '0 9 * * 1' },
      actions: [],
    })
    expect(form.triggerType).toBe('schedule')
    expect(form.cron).toBe('0 9 * * 1')
    // missing actions → default empty action provided
    expect(form.actions).toHaveLength(1)
  })

  it('parses dsl trigger', () => {
    const form = _apiRuleToForm({
      name: 'dsl-rule',
      trigger: { type: 'dsl', expr: 'msg.from === "alice"' },
      actions: [{ type: 'log', message: 'got it', level: 'debug' }],
    })
    expect(form.dslMode).toBe(true)
    expect(form.dslExpr).toBe('msg.from === "alice"')
    expect(form.actions[0].type).toBe('log')
    expect(form.actions[0].level).toBe('debug')
    expect(form.actions[0].message).toBe('got it')
  })

  it('parses on_send trigger with toHandles/notToHandles', () => {
    const form = _apiRuleToForm({
      name: 'send-rule',
      trigger: { type: 'on_send' },
      actions: [],
      conditions: { to_handles: ['alice', 'bob'], not_to_handles: ['carol'] },
    })
    expect(form.triggerType).toBe('on_send')
    expect(form.toHandles).toBe('alice, bob')
    expect(form.notToHandles).toBe('carol')
    // on_send: fromHandles should be empty
    expect(form.fromHandles).toBe('')
  })

  it('parses fromHandles/notFromHandles for non-on_send', () => {
    const form = _apiRuleToForm({
      name: 'r',
      trigger: { type: 'text_exact', pattern: 'yo' },
      actions: [],
      conditions: { from_handles: ['alice'], not_from_handles: ['bob'] },
    })
    expect(form.fromHandles).toBe('alice')
    expect(form.notFromHandles).toBe('bob')
    expect(form.toHandles).toBe('')
  })

  it('parses in_group=true → group_only', () => {
    const form = _apiRuleToForm({
      name: 'r',
      trigger: { type: 'always' },
      actions: [],
      conditions: { in_group: true },
    })
    expect(form.inGroup).toBe('group_only')
  })

  it('parses in_group=false → one_to_one', () => {
    const form = _apiRuleToForm({
      name: 'r',
      trigger: { type: 'always' },
      actions: [],
      conditions: { in_group: false },
    })
    expect(form.inGroup).toBe('one_to_one')
  })

  it('parses stop_on_match', () => {
    const form = _apiRuleToForm({
      name: 'r',
      trigger: { type: 'always' },
      actions: [],
      stop_on_match: true,
    })
    expect(form.stopOnMatch).toBe(true)
  })

  it('parses webhook action with headers (stringified)', () => {
    const form = _apiRuleToForm({
      name: 'r',
      trigger: { type: 'always' },
      actions: [{ type: 'webhook', url: 'https://x.co', method: 'GET', headers: { 'X-Key': 'val' } }],
    })
    const act = form.actions[0]
    expect(act.type).toBe('webhook')
    expect(act.url).toBe('https://x.co')
    expect(act.method).toBe('GET')
    expect(JSON.parse(act.headers)).toEqual({ 'X-Key': 'val' })
  })

  it('round-trips _formToApiRule → _apiRuleToForm for text_contains', () => {
    const original = {
      ...BASE_FORM,
      fromHandles: 'alice',
      inGroup: 'group_only' as const,
      stopOnMatch: true,
    }
    const api = _formToApiRule(original)
    const back = _apiRuleToForm(api)
    expect(back.name).toBe(original.name)
    expect(back.triggerType).toBe('text_contains')
    expect(back.pattern).toBe('hello')
    expect(back.fromHandles).toBe('alice')
    expect(back.inGroup).toBe('group_only')
    expect(back.stopOnMatch).toBe(true)
  })
})

// ===========================================================================
// AccentColorPicker
// ===========================================================================
describe('AccentColorPicker', () => {
  it('renders text input with provided hex value', () => {
    render(<AccentColorPicker value="#bd93f9" onChange={() => {}} />)
    const input = screen.getByLabelText('Accent color hex value') as HTMLInputElement
    expect(input.value).toBe('#bd93f9')
  })

  it('renders with empty value (shows placeholder)', () => {
    render(<AccentColorPicker value="" onChange={() => {}} />)
    const input = screen.getByLabelText('Accent color hex value') as HTMLInputElement
    expect(input.value).toBe('')
    expect(input.placeholder).toBe('theme default')
  })

  it('calls onChange with valid hex when typed', () => {
    const onChange = vi.fn()
    render(<AccentColorPicker value="" onChange={onChange} />)
    const input = screen.getByLabelText('Accent color hex value')
    fireEvent.change(input, { target: { value: '#ff0000' } })
    expect(onChange).toHaveBeenCalledWith('#ff0000')
  })

  it('does not call onChange when hex is invalid', () => {
    const onChange = vi.fn()
    render(<AccentColorPicker value="" onChange={onChange} />)
    const input = screen.getByLabelText('Accent color hex value')
    fireEvent.change(input, { target: { value: 'notahex' } })
    expect(onChange).not.toHaveBeenCalled()
  })

  it('reverts invalid draft to saved value on blur', () => {
    render(<AccentColorPicker value="#ff0000" onChange={() => {}} />)
    const input = screen.getByLabelText('Accent color hex value') as HTMLInputElement
    fireEvent.change(input, { target: { value: 'bad' } })
    expect(input.value).toBe('bad')
    fireEvent.blur(input)
    expect(input.value).toBe('#ff0000')
  })

  it('does not revert valid draft on blur', () => {
    render(<AccentColorPicker value="#ff0000" onChange={() => {}} />)
    const input = screen.getByLabelText('Accent color hex value') as HTMLInputElement
    fireEvent.change(input, { target: { value: '#00ff00' } })
    fireEvent.blur(input)
    expect(input.value).toBe('#00ff00')
  })

  it('native picker change calls onChange', () => {
    const onChange = vi.fn()
    render(<AccentColorPicker value="#bd93f9" onChange={onChange} />)
    const native = document.querySelector('input[type="color"]') as HTMLInputElement
    fireEvent.change(native, { target: { value: '#123456' } })
    expect(onChange).toHaveBeenCalledWith('#123456')
  })

  it('swatch button is labeled "Open color picker"', () => {
    render(<AccentColorPicker value="#bd93f9" onChange={() => {}} />)
    expect(screen.getByRole('button', { name: 'Open color picker' })).toBeInTheDocument()
  })

  it('updates draft when parent resets value via prop change', () => {
    const { rerender } = render(<AccentColorPicker value="#ff0000" onChange={() => {}} />)
    const input = screen.getByLabelText('Accent color hex value') as HTMLInputElement
    expect(input.value).toBe('#ff0000')
    rerender(<AccentColorPicker value="#00ff00" onChange={() => {}} />)
    expect(input.value).toBe('#00ff00')
  })
})

// ===========================================================================
// PasswordSection
// ===========================================================================
describe('PasswordSection', () => {
  beforeEach(() => {
    vi.spyOn(toast, 'error').mockImplementation(() => '')
    vi.spyOn(toast, 'success').mockImplementation(() => '')
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  function renderSection(fetchData: unknown, fetchOk = true) {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: fetchOk,
      json: async () => fetchData,
    })
    vi.stubGlobal('fetch', fetchMock)
    const qc = makeQC()
    render(
      <QueryClientProvider client={qc}>
        <PasswordSection />
      </QueryClientProvider>
    )
    return fetchMock
  }

  it('shows "No password is set" when auth disabled', async () => {
    renderSection({ auth_enabled: false })
    await waitFor(() =>
      expect(screen.getByText(/No password is set/i)).toBeInTheDocument()
    )
    // current password field should NOT appear
    expect(screen.queryByLabelText(/current password/i)).not.toBeInTheDocument()
  })

  it('shows "A password is currently set" when auth enabled', async () => {
    renderSection({ auth_enabled: true })
    await waitFor(() =>
      expect(screen.getByText(/A password is currently set/i)).toBeInTheDocument()
    )
    // current password field IS shown
    expect(screen.getByLabelText(/current password/i)).toBeInTheDocument()
  })

  it('shows toast.error when passwords do not match', async () => {
    renderSection({ auth_enabled: false })
    await waitFor(() => screen.getByText(/No password is set/i))

    fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'pass1234' } })
    fireEvent.change(screen.getByLabelText('Confirm new password'), { target: { value: 'pass9999' } })
    fireEvent.click(screen.getByRole('button', { name: /set password/i }))

    expect(toast.error).toHaveBeenCalledWith('Passwords do not match.')
  })

  it('calls POST and shows toast.success on successful set', async () => {
    const fetchMock = vi.fn()
      // First call: GET /api/ui/settings/password (query)
      .mockResolvedValueOnce({ ok: true, json: async () => ({ auth_enabled: false }) })
      // Second call: POST /api/ui/settings/password (submit)
      .mockResolvedValueOnce({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQC(<PasswordSection />)
    await waitFor(() => screen.getByText(/No password is set/i))

    fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'correct-horse' } })
    fireEvent.change(screen.getByLabelText('Confirm new password'), { target: { value: 'correct-horse' } })
    fireEvent.click(screen.getByRole('button', { name: /set password/i }))

    await waitFor(() => expect(toast.success).toHaveBeenCalledWith('Password set.'))
    // Fields cleared after success
    const newPw = screen.getByLabelText('New password') as HTMLInputElement
    expect(newPw.value).toBe('')
  })

  it('shows toast.error from API detail on failure', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ auth_enabled: false }) })
      .mockResolvedValueOnce({ ok: false, json: async () => ({ detail: 'Wrong password' }) })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQC(<PasswordSection />)
    await waitFor(() => screen.getByText(/No password is set/i))

    fireEvent.change(screen.getByLabelText('New password'), { target: { value: 'abc123' } })
    fireEvent.change(screen.getByLabelText('Confirm new password'), { target: { value: 'abc123' } })
    fireEvent.click(screen.getByRole('button', { name: /set password/i }))

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Wrong password'))
  })

  it('Remove password button absent when auth disabled', async () => {
    renderSection({ auth_enabled: false })
    await waitFor(() => screen.getByText(/No password is set/i))
    expect(screen.queryByRole('button', { name: /remove password/i })).not.toBeInTheDocument()
  })

  it('Remove password button present when auth enabled', async () => {
    renderSection({ auth_enabled: true })
    await waitFor(() => screen.getByText(/A password is currently set/i))
    expect(screen.getByRole('button', { name: /remove password/i })).toBeInTheDocument()
  })

  it('handleClear: confirm=false → no fetch POST', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ auth_enabled: true }) })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQC(<PasswordSection />)
    await waitFor(() => screen.getByText(/A password is currently set/i))

    fireEvent.click(screen.getByRole('button', { name: /remove password/i }))
    // Only the initial GET should have been called; no POST
    expect(fetchMock).toHaveBeenCalledTimes(1)
    vi.mocked(window.confirm).mockRestore()
  })

  it('handleClear: confirm=true → calls POST with clear:true', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ auth_enabled: true }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)

    renderWithQC(<PasswordSection />)
    await waitFor(() => screen.getByText(/A password is currently set/i))

    fireEvent.click(screen.getByRole('button', { name: /remove password/i }))
    await waitFor(() => expect(toast.success).toHaveBeenCalledWith('Password removed. Auth is now disabled.'))

    const postCall = fetchMock.mock.calls[1]
    expect(postCall[1].method).toBe('POST')
    const body = JSON.parse(postCall[1].body)
    expect(body.clear).toBe(true)
    vi.mocked(window.confirm).mockRestore()
  })
})
