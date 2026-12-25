import { getPushKey, removePushSubscription, savePushSubscription } from '../api'

export type PushSupport = 'ok' | 'needs-https' | 'needs-home-screen' | 'unsupported'

function isAppleMobile(): boolean {
  return (
    /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    // iPadOS reports itself as a Mac.
    (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
  )
}

export function pushSupport(): PushSupport {
  if (!window.isSecureContext) return 'needs-https'
  if ('serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window) return 'ok'
  // iOS only offers web push to apps opened from the Home Screen.
  return isAppleMobile() && !window.matchMedia('(display-mode: standalone)').matches
    ? 'needs-home-screen'
    : 'unsupported'
}

function decodeKey(key: string): Uint8Array {
  const base64 = key.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(key.length / 4) * 4, '=')
  return Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))
}

async function withTimeout<T>(work: Promise<T>, ms: number, message: string): Promise<T> {
  let timer: ReturnType<typeof setTimeout>
  const timeout = new Promise<never>((_, reject) => {
    timer = setTimeout(() => reject(new Error(message)), ms)
  })
  return Promise.race([work, timeout]).finally(() => clearTimeout(timer))
}

export async function currentSubscription(): Promise<PushSubscription | null> {
  const reg = await navigator.serviceWorker.getRegistration()
  return (await reg?.pushManager.getSubscription()) ?? null
}

/** Must be called straight from a tap: iOS only shows the permission prompt then. */
export async function enablePush(): Promise<PushSubscription> {
  if ((await Notification.requestPermission()) !== 'granted') {
    throw new Error('Alerts are blocked for Chatwire. Allow them in your device settings.')
  }
  const reg = await withTimeout(
    navigator.serviceWorker.ready,
    10_000,
    'Chatwire’s background worker did not start. Reload the page and try again.',
  )
  const applicationServerKey = decodeKey(await getPushKey())
  const options = { userVisibleOnly: true, applicationServerKey }
  // A subscription made with an older server key can't be reused.
  const existing = await reg.pushManager.getSubscription()
  const oldKey = existing?.options.applicationServerKey
  if (existing && oldKey && String(new Uint8Array(oldKey)) !== String(applicationServerKey)) {
    await existing.unsubscribe()
  }
  const sub = await reg.pushManager.subscribe(options)
  await savePushSubscription(sub.toJSON())
  return sub
}

export async function disablePush(): Promise<void> {
  const sub = await currentSubscription()
  if (!sub) return
  await removePushSubscription(sub.endpoint)
  await sub.unsubscribe()
}
