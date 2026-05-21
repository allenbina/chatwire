/**
 * Global client state via Zustand.
 *
 * Kept deliberately small: only state that genuinely crosses component
 * boundaries (selected conversation, optimistic messages, sidebar open on
 * mobile) lives here. Everything else is local component state or
 * react-query cache.
 */
import { create } from 'zustand'
import type { Message } from './api'

interface OptimisticMessage extends Message {
  pending: true
}

export interface InstallProgress {
  name: string
  status: 'installing' | 'success' | 'failed'
  error?: string
}

interface ChatState {
  /** Currently open conversation handle, or null for the list view. */
  activeHandle: string | null
  setActiveHandle: (handle: string | null) => void

  /**
   * Optimistic messages keyed by handle. These are displayed immediately
   * on send and removed when the SSE event confirms delivery (matching by
   * text + approximate timestamp).
   */
  optimistic: Record<string, OptimisticMessage[]>
  addOptimistic: (handle: string, msg: OptimisticMessage) => void
  clearOptimistic: (handle: string, rowid: number) => void

  /** Session-scoped set of dismissed failed message rowids. */
  dismissedMessages: Set<number>
  dismissMessage: (rowid: number) => void

  /** Mobile: is the sidebar drawer open? */
  sidebarOpen: boolean
  setSidebarOpen: (open: boolean) => void

  /** Non-blocking plugin install progress (shown as top-bar banner). */
  installProgress: InstallProgress | null
  setInstallProgress: (progress: InstallProgress | null) => void
}

let _nextOptId = -1

export const useChatStore = create<ChatState>((set) => ({
  activeHandle: null,
  setActiveHandle: (handle) => set({ activeHandle: handle }),

  optimistic: {},
  addOptimistic: (handle, msg) =>
    set((s) => ({
      optimistic: {
        ...s.optimistic,
        [handle]: [...(s.optimistic[handle] ?? []), msg],
      },
    })),
  clearOptimistic: (handle, rowid) =>
    set((s) => ({
      optimistic: {
        ...s.optimistic,
        [handle]: (s.optimistic[handle] ?? []).filter((m) => m.rowid !== rowid),
      },
    })),

  dismissedMessages: new Set<number>(),
  dismissMessage: (rowid) =>
    set((s) => {
      const next = new Set(s.dismissedMessages)
      next.add(rowid)
      return { dismissedMessages: next }
    }),

  sidebarOpen: false,
  setSidebarOpen: (open) => set({ sidebarOpen: open }),

  installProgress: null,
  setInstallProgress: (progress) => set({ installProgress: progress }),
}))

/** Create a temporary (negative) rowid for an optimistic message. */
export function nextOptimisticId(): number {
  return _nextOptId--
}
