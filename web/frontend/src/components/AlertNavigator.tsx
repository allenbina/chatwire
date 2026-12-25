import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

/** Opens the right chat when an alert is tapped while the app is already open. */
export function AlertNavigator() {
  const navigate = useNavigate()
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return
    const onMessage = (event: MessageEvent) => {
      const { type, url } = event.data ?? {}
      if (type === 'open-chat' && typeof url === 'string' && /^\/(?!\/)/.test(url)) navigate(url)
    }
    navigator.serviceWorker.addEventListener('message', onMessage)
    return () => navigator.serviceWorker.removeEventListener('message', onMessage)
  }, [navigate])
  return null
}
