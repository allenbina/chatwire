/**
 * Sidebar list of conversations, sorted by the backend (favorites first,
 * then recency). Clicking a row navigates to /app/chat/:handle and sets
 * the active handle in the zustand store.
 *
 * Data is fetched by react-query; refetched every 30 s in the background.
 * Both 1:1 (kind=handle) and group (kind=group) conversations are rendered.
 *
 * Accessibility:
 *  - <nav aria-label="Conversations"> wrapper
 *  - <ul role="list"> / <li role="listitem"> for semantic list structure
 *  - aria-current="page" on the active conversation row
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'
import { fetchConversations, markSeen, markAllSeen, convRouteKey, type Conversation } from '../api'
import { useChatStore } from '../store'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

function avatarLabel(convo: Conversation): string {
  if (convo.kind === 'group') return '##'
  const name = convo.name || convo.handle
  return (name.trim()[0] ?? '?').toUpperCase()
}

function ConversationRow({ convo }: { convo: Conversation }) {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { handle: activeHandle } = useParams()
  const setActiveHandle = useChatStore((s) => s.setActiveHandle)
  const setSidebarOpen = useChatStore((s) => s.setSidebarOpen)

  const routeKey = convRouteKey(convo)
  const isActive = activeHandle === routeKey
  const displayName = convo.name || (convo.kind === 'handle' ? convo.handle : '(group)')
  const rawHandle = convo.kind === 'handle' ? convo.handle : convo.guid

  function handleClick() {
    setActiveHandle(rawHandle)
    setSidebarOpen(false)
    navigate(`/chat/${encodeURIComponent(routeKey)}`)
    // Mark as seen immediately — fire-and-forget, then refresh the list
    if (convo.last_rowid) {
      markSeen(rawHandle, convo.last_rowid).then(() => {
        qc.invalidateQueries({ queryKey: ['conversations'] })
      })
    }
  }

  return (
    <li role="listitem">
      <button
        onClick={handleClick}
        aria-current={isActive ? 'page' : undefined}
        className={cn(
          'w-full text-left flex items-center gap-3 px-[var(--spacing-sidebar)] py-[var(--spacing-sidebar)]',
          'hover:bg-[--color-sidebar-hover] transition-colors',
          isActive && 'bg-[--color-sidebar-active]',
        )}
      >
        {/* Avatar — round for 1:1, rounded-lg for groups */}
        <Avatar
          className={cn(
            'flex-shrink-0 h-9 w-9 bg-[--color-bg-secondary]',
            convo.kind === 'group' ? 'rounded-lg' : 'rounded-full',
          )}
          aria-hidden="true"
        >
          <AvatarFallback
            className={cn(
              'bg-[--color-bg-secondary] text-[--color-accent] font-semibold text-sm',
              convo.kind === 'group' ? 'rounded-lg' : 'rounded-full',
            )}
          >
            {avatarLabel(convo)}
          </AvatarFallback>
        </Avatar>

        {/* Name + preview */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-1">
            <span
              className={cn(
                'text-[length:var(--font-size-sidebar)] font-medium truncate',
                convo.is_favorite
                  ? 'text-[--color-warning]'
                  : 'text-[--color-text-primary]',
              )}
            >
              {convo.is_favorite && <span className="mr-1 text-xs">&#9733;</span>}
              {convo.kind === 'group' && (
                <span className="mr-1 text-xs opacity-60">[G]</span>
              )}
              {displayName}
            </span>
            <span className="flex-shrink-0 text-xs text-[--color-text-muted]">
              {convo.last}
            </span>
          </div>
          <div className="flex items-center justify-between gap-1 mt-0.5">
            <p className="text-xs text-[--color-text-muted] truncate flex items-center gap-1">
              {convo.has_media && !convo.preview ? (
                <>
                  <svg className="w-3.5 h-3.5 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2}
                       viewBox="0 0 24 24" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                    <circle cx="8.5" cy="8.5" r="1.5"/>
                    <polyline points="21 15 16 10 5 21"/>
                  </svg>
                  <span>Photo</span>
                </>
              ) : (
                convo.preview || '\u00a0'
              )}
            </p>
            {/* Show badge when unseen (cross-interface read state) or n > 0 (iMessage unread) */}
            {(convo.unseen !== false && convo.n > 0) && (
              <Badge
                className="flex-shrink-0 min-w-[1.25rem] h-5 rounded-full
                           bg-[--color-accent] text-[--color-bg-primary]
                           text-[10px] font-bold px-1 hover:bg-[--color-accent]"
              >
                {convo.n > 99 ? '99+' : convo.n}
              </Badge>
            )}
            {/* Unseen dot: seen by other interface, no iMessage unread count, but we haven't opened it */}
            {convo.unseen === true && convo.n === 0 && (
              <span
                className="flex-shrink-0 w-2 h-2 rounded-full bg-[--color-accent]"
                aria-label="New messages"
              />
            )}
          </div>
        </div>
      </button>
    </li>
  )
}

export function ConversationList() {
  const qc = useQueryClient()
  const { data, isLoading, isError } = useQuery({
    queryKey: ['conversations'],
    queryFn: fetchConversations,
    refetchInterval: 30_000,
    staleTime: 10_000,
  })

  const markAllMutation = useMutation({
    mutationFn: markAllSeen,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['conversations'] }),
  })

  const hasUnseen = data?.some((c) => c.unseen) ?? false

  if (isLoading) {
    return (
      <div className="p-4 text-sm text-[--color-text-muted] animate-pulse">
        Loading conversations&hellip;
      </div>
    )
  }

  if (isError || !data) {
    return (
      <div className="p-4 text-sm text-[--color-error]">
        Failed to load conversations.
      </div>
    )
  }

  if (data.length === 0) {
    return (
      <div className="p-4 text-sm text-[--color-text-muted]">
        No conversations yet.
      </div>
    )
  }

  return (
    <nav aria-label="Conversations">
      {hasUnseen && (
        <div className="flex justify-end px-3 py-1 border-b border-[--color-border]">
          <button
            type="button"
            onClick={() => markAllMutation.mutate()}
            disabled={markAllMutation.isPending}
            className="text-[10px] text-[--color-text-muted] hover:text-[--color-accent] transition-colors"
          >
            Mark all read
          </button>
        </div>
      )}
      <ul role="list" className="py-1">
        {data.map((c) => (
          <ConversationRow key={convRouteKey(c)} convo={c} />
        ))}
      </ul>
    </nav>
  )
}
