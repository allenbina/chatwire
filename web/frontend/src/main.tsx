import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { applyTheme } from './hooks/useTheme.ts'

// Apply the persisted theme immediately (before first render) to avoid FOUC.
const saved = localStorage.getItem('chatwire-theme')
applyTheme(saved ?? 'dracula')

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
