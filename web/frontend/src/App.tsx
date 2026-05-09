import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState, useEffect } from 'react'

const queryClient = new QueryClient()

function HealthCheck() {
  const [health, setHealth] = useState<{ ok: boolean; release: string } | null>(null)

  useEffect(() => {
    fetch('/healthz')
      .then(r => r.json())
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [])

  return (
    <div className="min-h-screen bg-bg-primary text-text-primary flex items-center justify-center">
      <div className="bg-bg-secondary rounded-lg p-8 shadow-lg max-w-md w-full">
        <h1 className="text-2xl font-bold text-accent mb-4">Chatwire</h1>
        <p className="text-text-secondary mb-4">React + Vite + TypeScript scaffold</p>
        {health ? (
          <div className="space-y-2">
            <p className="text-success">Server: connected</p>
            <p className="text-text-muted">Release: {health.release}</p>
          </div>
        ) : (
          <p className="text-error">Server: disconnected</p>
        )}
      </div>
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <HealthCheck />
    </QueryClientProvider>
  )
}
