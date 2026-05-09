import React, { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import ReactDOM from 'react-dom'
import './index.css'
import App from './App.tsx'
import { applyTheme } from './hooks/useTheme.ts'

// Apply the persisted theme immediately (before first render) to avoid FOUC.
const saved = localStorage.getItem('chatwire-theme')
applyTheme(saved ?? 'dracula')

// Conditionally load axe-core in development for a11y warnings in the console.
if (import.meta.env.DEV) {
  import('@axe-core/react').then(({ default: axe }) => {
    axe(React, ReactDOM, 1000)
  }).catch(() => {/* axe not available — safe to ignore */})
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
