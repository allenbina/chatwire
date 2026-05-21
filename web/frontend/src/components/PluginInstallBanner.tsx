/**
 * PluginInstallBanner — non-blocking top-bar banner that shows plugin
 * install progress. Replaces the old blocking InstallOverlay modal.
 *
 * States:
 *  - installing: spinner + "Installing {name}..."
 *  - success: "Installed {name}" with auto-dismiss after 5s
 *  - failed: friendly error message with dismiss button
 */
import { useEffect, useRef } from 'react'
import { X, Loader2, CheckCircle2, AlertCircle } from 'lucide-react'
import { useChatStore } from '../store'

/** Transform raw pip errors into user-friendly messages. */
function friendlyError(raw?: string): string {
  if (!raw) return 'Unknown error.'
  if (
    raw.includes('Could not find a version that satisfies') ||
    raw.includes('No matching distribution found')
  ) {
    return 'Package not found on PyPI. It may not be published yet.'
  }
  if (
    raw.includes('ConnectionError') ||
    raw.includes('NewConnectionError') ||
    raw.includes('getaddrinfo failed') ||
    raw.includes('Network is unreachable')
  ) {
    return 'Network error — check your internet connection.'
  }
  // Strip common pip prefix noise
  const stripped = raw.replace(/^pip install failed \(exit \d+\):?\s*/i, '').trim()
  return stripped || raw
}

export function PluginInstallBanner() {
  const progress = useChatStore((s) => s.installProgress)
  const setProgress = useChatStore((s) => s.setInstallProgress)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Auto-dismiss success after 5 seconds
  useEffect(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current)
      timerRef.current = null
    }
    if (progress?.status === 'success') {
      timerRef.current = setTimeout(() => setProgress(null), 5000)
    }
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [progress?.status, setProgress])

  if (!progress) return null

  return (
    <div
      role="status"
      aria-live="polite"
      className={`flex items-center gap-2 px-4 py-1.5 text-xs font-medium border-b ${
        progress.status === 'failed'
          ? 'bg-destructive/10 border-destructive/20 text-destructive'
          : progress.status === 'success'
            ? 'bg-green-500/10 border-green-500/20 text-green-500'
            : 'bg-blue-500/10 border-blue-500/20 text-blue-400'
      }`}
      data-testid="plugin-install-banner"
    >
      {/* Icon */}
      {progress.status === 'installing' && (
        <Loader2 className="w-3.5 h-3.5 flex-shrink-0 animate-spin" aria-hidden="true" />
      )}
      {progress.status === 'success' && (
        <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" aria-hidden="true" />
      )}
      {progress.status === 'failed' && (
        <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" aria-hidden="true" />
      )}

      {/* Message */}
      <span className="flex-1 truncate">
        {progress.status === 'installing' && `Installing ${progress.name}...`}
        {progress.status === 'success' && `Installed ${progress.name}`}
        {progress.status === 'failed' &&
          `Failed to install ${progress.name}: ${friendlyError(progress.error)}`}
      </span>

      {/* Dismiss button (always shown for failed, shown for success too) */}
      {(progress.status === 'failed' || progress.status === 'success') && (
        <button
          type="button"
          onClick={() => setProgress(null)}
          className="flex-shrink-0 opacity-70 hover:opacity-100 transition-opacity"
          aria-label="Dismiss"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  )
}
