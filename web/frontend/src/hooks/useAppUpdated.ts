import { useEffect, useState } from 'react'

/**
 * True once a new version of the app has been installed in the background and a
 * reload would show it. Stays false when the app is installed for the first time.
 *
 * Watches the new worker itself as well as `controllerchange`, so it does not
 * depend on the browser sending that one event.
 */
export function useAppUpdated(): boolean {
  const [updated, setUpdated] = useState(false)

  useEffect(() => {
    if (!('serviceWorker' in navigator)) return
    const sw = navigator.serviceWorker
    const cleanup = new AbortController()
    const { signal } = cleanup
    let controlled = Boolean(sw.controller)

    sw.addEventListener(
      'controllerchange',
      () => {
        // The first worker taking over is an install, not an update.
        if (controlled) setUpdated(true)
        controlled = true
      },
      { signal },
    )

    const watch = (worker: ServiceWorker | null) => {
      if (!worker || !sw.controller) return
      const check = () => {
        if (worker.state === 'activated') setUpdated(true)
      }
      worker.addEventListener('statechange', check, { signal })
      check()
    }

    sw.ready
      .then((reg) => {
        if (signal.aborted) return
        // An update may already be under way by the time the page gets here.
        watch(reg.installing ?? reg.waiting)
        reg.addEventListener('updatefound', () => watch(reg.installing), { signal })
        // Phones resume an open app without loading it again, so look then too.
        document.addEventListener(
          'visibilitychange',
          () => {
            if (document.visibilityState === 'visible') reg.update().catch(() => {})
          },
          { signal },
        )
      })
      .catch(() => {})

    return () => cleanup.abort()
  }, [])

  return updated
}
