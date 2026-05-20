/**
 * ConnectionBanner — shows an amber banner when the chatwire server is
 * unreachable for longer than the configured heartbeat threshold.
 *
 * Polls /api/heartbeat every 10 seconds. When the server comes back,
 * auto-dismisses the banner and shows a brief "Reconnected" toast.
 *
 * Distinct from the useOnline "Offline" banner (which detects browser-level
 * network loss) — this detects server-specific unreachability.
 */
import { useState, useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { toast } from 'sonner'

interface HeartbeatResponse {
  ok: boolean
  ts: number
  bridge_alive: boolean
  last_heartbeat: number | null
  last_message_ts: string | number | null
}

function formatAgo(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)}s ago`
  if (seconds < 3600) return `${Math.round(seconds / 60)}m ago`
  return `${Math.round(seconds / 3600)}h ago`
}

export function ConnectionBanner() {
  const [firstFailAt, setFirstFailAt] = useState<number | null>(null)
  const [wasDown, setWasDown] = useState(false)
  const [now, setNow] = useState(() => Date.now())
  const thresholdRef = useRef(60)

  // Fetch heartbeat settings to get the threshold
  const { data: settingsData } = useQuery<{ heartbeat_alert_seconds: number }>({
    queryKey: ['settings-notifications'],
    queryFn: () =>
      fetch('/api/ui/settings/notifications', { credentials: 'same-origin' }).then((r) => r.json()),
    staleTime: 60_000,
  })

  useEffect(() => {
    if (settingsData?.heartbeat_alert_seconds !== undefined) {
      thresholdRef.current = settingsData.heartbeat_alert_seconds
    }
  }, [settingsData?.heartbeat_alert_seconds])

  // Poll heartbeat every 10 seconds
  const { data, isError } = useQuery<HeartbeatResponse>({
    queryKey: ['heartbeat'],
    queryFn: () =>
      fetch('/api/heartbeat', { credentials: 'same-origin' }).then((r) => {
        if (!r.ok) throw new Error(`${r.status}`)
        return r.json()
      }),
    refetchInterval: 10_000,
    retry: false,
  })

  // Tick timer for "last seen X ago" display
  useEffect(() => {
    if (firstFailAt === null) return
    const id = setInterval(() => setNow(Date.now()), 5_000)
    return () => clearInterval(id)
  }, [firstFailAt])

  // Track when failures start / server comes back
  useEffect(() => {
    if (isError || !data) {
      if (firstFailAt === null) {
        setFirstFailAt(Date.now())
      }
    } else {
      if (firstFailAt !== null) {
        // Server is back
        if (wasDown) {
          toast.success('Reconnected to server')
          setWasDown(false)
        }
        setFirstFailAt(null)
      }
    }
  }, [data, isError]) // eslint-disable-line react-hooks/exhaustive-deps

  // Determine if we should show the banner
  const threshold = thresholdRef.current
  if (threshold === 0) return null // disabled
  if (firstFailAt === null) return null // server is reachable

  const downForMs = now - firstFailAt
  const downForS = downForMs / 1000

  if (downForS < threshold) return null // not long enough yet

  // Mark that we showed the banner (so we know to toast "Reconnected")
  if (!wasDown) {
    setWasDown(true)
  }

  return (
    <div className="px-4 py-2 bg-amber-500/10 border-b border-amber-500/30 flex items-center gap-2">
      <span className="w-2 h-2 rounded-full bg-amber-500 flex-shrink-0 animate-pulse" aria-hidden="true" />
      <span className="text-xs text-amber-700 dark:text-amber-400 font-medium">
        Server unreachable — last seen {formatAgo(downForS)}
      </span>
    </div>
  )
}
