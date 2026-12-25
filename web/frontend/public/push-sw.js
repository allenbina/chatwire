// Loaded into the generated service worker (see importScripts in vite.config.ts).

function chatUrl(data) {
  const key = data.chat || data.handle
  return key ? `/chat/${encodeURIComponent(key)}` : '/'
}

self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data ? event.data.json() : {}
  } catch {
    // Show a generic alert: iOS turns alerts off for apps that receive a push
    // without showing anything.
  }
  event.waitUntil(
    self.registration.showNotification(data.title || 'Chatwire', {
      body: data.body || 'New message',
      tag: data.tag || undefined,
      // Alert again when a newer message replaces the last one from this chat.
      renotify: Boolean(data.tag),
      icon: '/icons/icon-192.png',
      data: { url: chatUrl(data) },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data?.url || '/'
  event.waitUntil(
    (async () => {
      const open = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
      const app = open.find((c) => new URL(c.url).pathname !== '/popout')
      if (!app) return self.clients.openWindow(url)
      app.postMessage({ type: 'open-chat', url })
      return app.focus()
    })(),
  )
})
