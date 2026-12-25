import { act, render, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'sonner'
import { Toaster } from './sonner'

function setScreen(phone: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: query === '(max-width: 767px)' && phone,
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

describe('Toaster', () => {
  afterEach(() => vi.unstubAllGlobals())

  it.each([
    [true, 'top', 'center'],
    [false, 'bottom', 'right'],
  ])('phone=%s puts toasts at %s %s', async (phone, y, x) => {
    setScreen(phone)
    render(<Toaster />)
    act(() => void toast('Hello'))
    await waitFor(() => {
      const el = document.querySelector<HTMLElement>('[data-sonner-toaster]')
      expect(el?.dataset.yPosition).toBe(y)
      expect(el?.dataset.xPosition).toBe(x)
    })
  })
})
