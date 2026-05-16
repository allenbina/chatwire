/**
 * Subscribes to the /events SSE stream and calls `onEvent` for each
 * parsed JSON payload. Automatically reconnects on connection drop.
 *
 * Tracks disconnection time — on reconnect, calls `onReconnect` with
 * the duration of the outage in seconds (for catch-up summary notifications).
 *
 * Returns a cleanup function (also called on unmount).
 */
import { useEffect, useRef } from 'react'

export interface SSEEvent {
  handle?: string
  name?: string
  rowid?: number
  text?: string
  from_me?: boolean
  date?: number
  ts?: string
  [key: string]: unknown
}

interface UseSSEOptions {
  onEvent: (event: SSEEvent) => void
  /** Called when SSE reconnects after being down. Receives outage duration in seconds. */
  onReconnect?: (outageSeconds: number) => void
  /** Whether to actually subscribe. Default true. */
  enabled?: boolean
}

export function useSSE({ onEvent, onReconnect, enabled = true }: UseSSEOptions) {
  const onEventRef = useRef(onEvent)
  onEventRef.current = onEvent
  const onReconnectRef = useRef(onReconnect)
  onReconnectRef.current = onReconnect

  useEffect(() => {
    if (!enabled) return

    let es: EventSource | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null
    let destroyed = false
    let disconnectedAt: number | null = null
    let hasConnectedOnce = false

    function connect() {
      if (destroyed) return
      es = new EventSource('/events', { withCredentials: true })

      es.onopen = () => {
        if (hasConnectedOnce && disconnectedAt !== null) {
          const outageSeconds = (Date.now() - disconnectedAt) / 1000
          disconnectedAt = null
          if (onReconnectRef.current) {
            onReconnectRef.current(outageSeconds)
          }
        }
        hasConnectedOnce = true
      }

      es.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data) as SSEEvent
          onEventRef.current(data)
        } catch {
          // ignore malformed frames
        }
      }

      es.onerror = () => {
        es?.close()
        if (disconnectedAt === null) {
          disconnectedAt = Date.now()
        }
        if (!destroyed) {
          reconnectTimer = setTimeout(connect, 3000)
        }
      }
    }

    connect()

    return () => {
      destroyed = true
      if (reconnectTimer) clearTimeout(reconnectTimer)
      es?.close()
    }
  }, [enabled])
}
