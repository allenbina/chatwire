import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useAppUpdated } from './useAppUpdated'

class FakeWorker extends EventTarget {
  state = 'installing'
  activate() {
    this.state = 'activated'
    this.dispatchEvent(new Event('statechange'))
  }
}
class FakeRegistration extends EventTarget {
  installing: FakeWorker | null = null
  waiting: FakeWorker | null = null
  update = vi.fn().mockResolvedValue(undefined)
  find() {
    this.installing = new FakeWorker()
    this.dispatchEvent(new Event('updatefound'))
    return this.installing
  }
}

let reg: FakeRegistration
let container: EventTarget & { controller: object | null; ready: Promise<FakeRegistration> }

async function mount() {
  const hook = renderHook(() => useAppUpdated())
  await act(async () => {})
  return hook
}

describe('useAppUpdated', () => {
  beforeEach(() => {
    reg = new FakeRegistration()
    container = Object.assign(new EventTarget(), { controller: {}, ready: Promise.resolve(reg) })
    Object.defineProperty(navigator, 'serviceWorker', { value: container, configurable: true })
  })
  afterEach(() => {
    delete (navigator as unknown as Record<string, unknown>).serviceWorker
  })

  it('stays false on a first install, then reports a later update', async () => {
    container.controller = null
    const { result } = await mount()
    act(() => {
      reg.find().activate()
      container.controller = {}
      container.dispatchEvent(new Event('controllerchange'))
    })
    expect(result.current).toBe(false)
    act(() => void container.dispatchEvent(new Event('controllerchange')))
    expect(result.current).toBe(true)
  })

  it('notices an update without a controllerchange event', async () => {
    const { result } = await mount()
    let worker: FakeWorker
    act(() => void (worker = reg.find()))
    expect(result.current).toBe(false)
    act(() => worker.activate())
    expect(result.current).toBe(true)
  })

  it('notices an update that began before the page was ready', async () => {
    reg.installing = new FakeWorker()
    const { result } = await mount()
    act(() => reg.installing!.activate())
    expect(result.current).toBe(true)
  })

  it('looks for an update when the app comes back to the front', async () => {
    const { unmount } = await mount()
    document.dispatchEvent(new Event('visibilitychange'))
    expect(reg.update).toHaveBeenCalledTimes(1)
    unmount()
    document.dispatchEvent(new Event('visibilitychange'))
    expect(reg.update).toHaveBeenCalledTimes(1)
  })
})
