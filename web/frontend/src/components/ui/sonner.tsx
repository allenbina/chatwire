import { useSyncExternalStore } from 'react'
import {
  CircleCheck,
  Info,
  LoaderCircle,
  OctagonX,
  TriangleAlert,
} from 'lucide-react'
import { Toaster as Sonner } from 'sonner'
// Sonner also adds these styles in an inline <style> tag, which our Content
// Security Policy blocks. Without them toasts render below the visible page.
import 'sonner/dist/styles.css'
import { allSchemes } from '../../hooks/useTheme'

type ToasterProps = React.ComponentProps<typeof Sonner>

// Light scheme names set — used to derive Sonner's light/dark mode.
const lightSchemes = new Set(allSchemes.filter((s) => s.isLight).map((s) => s.name))

// Same breakpoint the layout uses to switch to the phone view.
const PHONE = '(max-width: 767px)'

function usePhone(): boolean {
  return useSyncExternalStore(
    (onChange) => {
      const query = window.matchMedia(PHONE)
      query.addEventListener('change', onChange)
      return () => query.removeEventListener('change', onChange)
    },
    () => window.matchMedia(PHONE).matches,
  )
}

// Clears the page header, and the clock and notch in the Home Screen app.
const PHONE_OFFSET = { top: 'calc(env(safe-area-inset-top, 0px) + 72px)' }

/**
 * Sonner toaster wired to our runtime theme system.
 *
 * Reads the stored theme name from localStorage (same key used by useTheme)
 * and derives whether the current theme is light/dark.  Falls back to
 * "dark" (Dracula default) if nothing is stored yet.
 *
 * On phones toasts sit at the top, so they don't cover the message box.
 */
const Toaster = ({ ...props }: ToasterProps) => {
  const phone = usePhone()
  const stored = typeof window !== 'undefined'
    ? (localStorage.getItem('chatwire-theme') ?? 'dracula')
    : 'dracula'
  const isLight = lightSchemes.has(stored)
  const scheme: ToasterProps['theme'] = isLight ? 'light' : 'dark'

  return (
    <Sonner
      theme={scheme}
      position={phone ? 'top-center' : 'bottom-right'}
      offset={phone ? PHONE_OFFSET : undefined}
      mobileOffset={phone ? PHONE_OFFSET : undefined}
      className="toaster group"
      icons={{
        success: <CircleCheck className="h-4 w-4" />,
        info: <Info className="h-4 w-4" />,
        warning: <TriangleAlert className="h-4 w-4" />,
        error: <OctagonX className="h-4 w-4" />,
        loading: <LoaderCircle className="h-4 w-4 animate-spin" />,
      }}
      toastOptions={{
        classNames: {
          toast:
            'group toast group-[.toaster]:bg-background group-[.toaster]:text-foreground group-[.toaster]:border-border group-[.toaster]:shadow-lg',
          description: 'group-[.toast]:text-muted-foreground',
          actionButton: 'group-[.toast]:bg-primary group-[.toast]:text-primary-foreground',
          cancelButton: 'group-[.toast]:bg-muted group-[.toast]:text-muted-foreground',
        },
      }}
      {...props}
    />
  )
}

export { Toaster }
