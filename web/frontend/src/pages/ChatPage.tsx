/**
 * Main chat view: Layout shell + MessageList + ComposeBox.
 *
 * Handles the active conversation identified by the :handle URL param.
 * Subscribes to the /events SSE stream and invalidates the messages
 * query whenever a new message arrives for the active conversation.
 */
import { useParams, useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Layout } from '../components/Layout'
import { MessageList } from '../components/MessageList'
import { ComposeBox } from '../components/ComposeBox'
import { useChatStore } from '../store'
import { useSSE, type SSEEvent } from '../hooks/useSSE'

function EmptyState() {
  return (
    <div className="flex-1 flex items-center justify-center">
      <p className="text-[--color-text-muted] text-sm">
        Select a conversation to start chatting.
      </p>
    </div>
  )
}

function ActiveConversation({ handle }: { handle: string }) {
  const qc = useQueryClient()
  const clearOptimistic = useChatStore((s) => s.clearOptimistic)

  useSSE({
    onEvent: (event: SSEEvent) => {
      // Invalidate messages for the active conversation when a new
      // event arrives for it (either direction).
      if (event.handle && decodeURIComponent(event.handle) === handle) {
        qc.invalidateQueries({ queryKey: ['messages', handle] })
        // Clear any optimistic message that matches this rowid
        if (event.rowid != null) {
          clearOptimistic(handle, event.rowid)
        }
      }
      // Always refresh conversations sidebar (unread counts, previews)
      qc.invalidateQueries({ queryKey: ['conversations'] })
    },
  })

  return (
    <>
      <MessageList handle={handle} />
      <ComposeBox handle={handle} />
    </>
  )
}

export function ChatPage() {
  const { handle: encodedHandle } = useParams<{ handle: string }>()
  const navigate = useNavigate()
  const setActiveHandle = useChatStore((s) => s.setActiveHandle)

  const handle = encodedHandle ? decodeURIComponent(encodedHandle) : null

  useEffect(() => {
    setActiveHandle(handle)
    return () => setActiveHandle(null)
  }, [handle, setActiveHandle])

  return (
    <Layout>
      {handle ? (
        <ActiveConversation handle={handle} />
      ) : (
        <EmptyState />
      )}
    </Layout>
  )
}
