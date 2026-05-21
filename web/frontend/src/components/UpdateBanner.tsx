/**
 * UpdateBanner — shows a dismissible top banner when a new chatwire version
 * is available. Handles two sources:
 *
 *   1. GitHub Releases API — new PyPI/chatwire server release available.
 *   2. PWA service-worker update — the Workbox `autoUpdate` SW installed a
 *      new version while the app was open; a page reload picks it up.
 *
 * Dismissal behaviours:
 *   - "✕" (Dismiss)        — hides until a *newer* version is released.
 *                            Stores dismissed version in localStorage.
 *   - "Remind Me Later"    — hides for 24 hours. Stores a timestamp.
 */
import { useState, useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { toast } from 'sonner'
import { triggerUpdate } from '../api'

const DISMISSED_KEY = 'chatwire_update_dismissed_version'
const REMIND_LATER_KEY = 'chatwire_update_remind_later'

const RELEASES_LATEST_URL =
  'https://api.github.com/repos/allenbina/chatwire/releases/latest'

type BannerState = 'idle' | 'updating' | 'success' | 'failed'

function parseSemver(v: string): [number, number, number] {
  const parts = v.replace(/^v/, '').split('.').map(Number)
  return [parts[0] ?? 0, parts[1] ?? 0, parts[2] ?? 0]
}

function isNewer(latest: string, current: string): boolean {
  const [la, lb, lc] = parseSemver(latest)
  const [ca, cb, cc] = parseSemver(current)
  if (la !== ca) return la > ca
  if (lb !== cb) return lb > cb
  return lc > cc
}

export function UpdateBanner() {
  const [bannerState, setBannerState] = useState<BannerState>('idle')
  // True when Workbox auto-updated the SW and a reload will activate it.
  const [swUpdated, setSwUpdated] = useState(false)
  // Track local dismissal state so re-renders happen immediately on button click.
  const [dismissedVersion, setDismissedVersion] = useState<string | null>(
    () => localStorage.getItem(DISMISSED_KEY),
  )
  const [remindLaterUntil, setRemindLaterUntil] = useState<number>(
    () => Number(localStorage.getItem(REMIND_LATER_KEY) ?? '0'),
  )

  // Listen for the Workbox controllerchange event that fires after autoUpdate
  // installs and activates a new service worker.
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return
    const handler = () => setSwUpdated(true)
    navigator.serviceWorker.addEventListener('controllerchange', handler)
    return () => navigator.serviceWorker.removeEventListener('controllerchange', handler)
  }, [])

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: () => fetch('/healthz').then((r) => r.json()),
    staleTime: 60_000,
  })

  const { data: release } = useQuery<{ tag_name?: string; html_url?: string } | null>({
    queryKey: ['latest-release'],
    queryFn: () =>
      fetch(RELEASES_LATEST_URL)
        .then((r) => r.ok ? r.json() : null)
        .catch(() => null),
    staleTime: 10 * 60_000,
    gcTime: 10 * 60_000,
  })

  // --- PWA SW update — persistent toast (won't be missed on small screens) ---
  const swToastFired = useRef(false)
  useEffect(() => {
    if (swUpdated && !swToastFired.current) {
      swToastFired.current = true
      toast('App updated in background', {
        description: 'Reload to activate the new version.',
        duration: Infinity,
        action: {
          label: 'Reload',
          onClick: () => window.location.reload(),
        },
      })
    }
  }, [swUpdated])

  // --- GitHub release banner ---
  const currentVersion: string = health?.release ?? health?.version ?? ''
  const latestVersion: string = release?.tag_name?.replace(/^v/, '') ?? ''
  const releaseUrl: string =
    release?.html_url ??
    (latestVersion
      ? `https://github.com/allenbina/chatwire/releases/tag/v${latestVersion}`
      : 'https://github.com/allenbina/chatwire/releases')

  const remindLaterActive = remindLaterUntil > Date.now()

  if (
    !currentVersion ||
    !latestVersion ||
    !isNewer(latestVersion, currentVersion) ||
    dismissedVersion === latestVersion ||
    remindLaterActive
  ) {
    return null
  }

  function dismiss() {
    localStorage.setItem(DISMISSED_KEY, latestVersion)
    setDismissedVersion(latestVersion)
  }

  function remindLater() {
    const until = Date.now() + 24 * 60 * 60 * 1000
    localStorage.setItem(REMIND_LATER_KEY, String(until))
    setRemindLaterUntil(until)
  }

  async function handleUpdate() {
    setBannerState('updating')
    try {
      const result = await triggerUpdate()
      if (!result.ok) {
        // Standalone / manual download
        if (result.manual && result.url) {
          window.open(result.url, '_blank', 'noopener')
          setBannerState('idle')
          return
        }
        toast.error('Update failed', {
          description: result.error ?? 'Unknown error — check logs.',
        })
        setBannerState('failed')
        setTimeout(() => setBannerState('idle'), 3000)
        return
      }
      setBannerState('success')
      setTimeout(() => window.location.reload(), 3000)
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err)
      toast.error('Update failed', { description: msg })
      setBannerState('failed')
      setTimeout(() => setBannerState('idle'), 3000)
    }
  }

  const busy = bannerState === 'updating' || bannerState === 'success'

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col sm:flex-row sm:items-center justify-between gap-2
                 px-4 py-2 text-sm bg-[--warning] text-background"
    >
      {/* Version text */}
      <span className="flex-shrink-0">
        {bannerState === 'success'
          ? 'Updated! Reloading…'
          : `⬆ chatwire ${latestVersion} is available (you're on ${currentVersion})`}
      </span>

      {/* Action buttons */}
      <div className="flex items-center gap-2 flex-shrink-0">
        {/* Update Now / Download */}
        <button
          type="button"
          onClick={handleUpdate}
          disabled={busy}
          className="px-2.5 py-1 rounded text-xs font-semibold
                     bg-background text-foreground
                     hover:bg-background/90 disabled:opacity-60
                     transition-colors"
        >
          {bannerState === 'updating'
            ? 'Updating…'
            : bannerState === 'success'
              ? 'Reloading…'
              : 'Update Now'}
        </button>

        {/* Release Notes */}
        <a
          href={releaseUrl}
          target="_blank"
          rel="noopener"
          className="px-2.5 py-1 rounded text-xs font-medium
                     bg-background/20 hover:bg-background/30
                     transition-colors pointer-events-auto"
          tabIndex={busy ? -1 : undefined}
          aria-disabled={busy}
        >
          Release Notes
        </a>

        {/* Remind Me Later */}
        <button
          type="button"
          onClick={remindLater}
          disabled={busy}
          className="px-2.5 py-1 rounded text-xs font-medium
                     bg-background/20 hover:bg-background/30
                     disabled:opacity-60 transition-colors"
        >
          Remind Me Later
        </button>

        {/* Dismiss (this version permanently) */}
        <button
          type="button"
          onClick={dismiss}
          disabled={busy}
          aria-label="Dismiss update notification"
          className="ml-1 flex-shrink-0 opacity-80 hover:opacity-100
                     disabled:opacity-40 transition-opacity"
        >
          ✕
        </button>
      </div>
    </div>
  )
}
