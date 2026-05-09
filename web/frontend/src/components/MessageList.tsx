/**
 * Scrollable message feed for the active conversation.
 *
 * - Fetches messages via react-query (polling every 3 s as a fallback;
 *   real-time updates come from the SSE hook in ChatPage).
 * - Appends optimistic messages from the zustand store.
 * - Auto-scrolls to the bottom on new messages.
 * - Shows a "scroll to bottom" button when the user has scrolled up.
 */
import { useEffect, useRef, useState, useCallback } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { fetchMessages, type Message } from '../api'
import { useChatStore } from '../store'
import { MessageBubble } from './MessageBubble'

interface MessageListProps {
  handle: string
}

export function MessageList({ handle }: MessageListProps) {
  const queryClient = useQueryClient()
  const optimistic = useChatStore((s) => s.optimistic[handle] ?? [])
  const scrollRef = useRef<HTMLDivElement>(null)
  const atBottomRef = useRef(true)
  const [showScrollBtn, setShowScrollBtn] = useState(false)

  const { data, isLoading, isError } = useQuery({
    queryKey: ['messages', handle],
    queryFn: () => fetchMessages(handle, 0, 150),
    // Refetch every 5 s as a heartbeat; SSE delivers real-time updates.
    refetchInterval: 5_000,
    staleTime: 2_000,
  })

  const messages: Message[] = data?.messages ?? []
  const allMessages = [...messages, ...optimistic]

  // Scroll to bottom on new messages (only when already at bottom)
  useEffect(() => {
    const el = scrollRef.current
    if (!el) return
    if (atBottomRef.current) {
      el.scrollTop = el.scrollHeight
    }
  }, [allMessages.length])

  const handleScroll = useCallback(() => {
    const el = scrollRef.current
    if (!el) return
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80
    atBottomRef.current = nearBottom
    setShowScrollBtn(!nearBottom)
  }, [])

  function scrollToBottom() {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
    atBottomRef.current = true
    setShowScrollBtn(false)
  }

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-[--color-text-muted] text-sm animate-pulse">
        Loading messages&hellip;
      </div>
    )
  }

  if (isError) {
    return (
      <div className="flex-1 flex items-center justify-center text-[--color-error] text-sm">
        Failed to load messages.
      </div>
    )
  }

  return (
    <div className="relative flex-1 min-h-0">
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="absolute inset-0 overflow-y-auto flex flex-col gap-2 px-4 py-4"
      >
        {allMessages.length === 0 && (
          <p className="text-center text-sm text-[--color-text-muted] mt-8">
            No messages yet.
          </p>
        )}

        {allMessages.map((msg) => (
          <MessageBubble
            key={msg.rowid}
            msg={msg}
            pending={'pending' in msg && (msg as Message & { pending?: boolean }).pending === true}
          />
        ))}
      </div>

      {/* Scroll-to-bottom button */}
      {showScrollBtn && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-4 right-4 w-9 h-9 rounded-full shadow-lg
                     bg-[--color-accent] text-[--color-bg-primary] text-lg flex items-center justify-center
                     hover:bg-[--color-accent-hover] transition-colors"
          aria-label="Scroll to bottom"
        >
          &#8595;
        </button>
      )}
    </div>
  )
}
