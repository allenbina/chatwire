/**
 * Typed wrappers around the /api/ui/* endpoints.
 *
 * All endpoints use the same session cookie as the Jinja2 UI — no API
 * key needed. Credentials are included automatically by the browser on
 * same-origin requests (and via the Vite dev proxy for localhost).
 */

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface Attachment {
  path: string
  name: string
  mime: string
  kind: 'image' | 'video' | 'audio' | 'file'
  ready: boolean
  is_plugin: boolean
  total_bytes: number
}

export interface LinkPreview {
  title?: string
  url?: string
  description?: string
  image_url?: string
}

export interface Message {
  rowid: number
  date: number
  from_me: boolean
  ts: string
  text: string
  attachments: Attachment[]
  link_preview: LinkPreview | null
  // delivery fields (from_me only)
  status?: string
  service?: string
}

export interface Conversation {
  kind: string
  handle: string
  name: string
  preview: string
  has_media: boolean
  last_dt: number
  n: number
  all_handles: string[]
  is_favorite: boolean
  last: string
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, { credentials: 'same-origin', ...init })
  if (res.status === 401) {
    // Session expired — redirect to login page preserving current location.
    window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`
    throw new Error('Unauthenticated')
  }
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json() as Promise<T>
}

// ---------------------------------------------------------------------------
// Conversations
// ---------------------------------------------------------------------------

export async function fetchConversations(): Promise<Conversation[]> {
  const data = await fetchJson<{ conversations: Conversation[] }>('/api/ui/conversations')
  return data.conversations
}

// ---------------------------------------------------------------------------
// Messages
// ---------------------------------------------------------------------------

export async function fetchMessages(
  handle: string,
  since = 0,
  limit = 100,
): Promise<{ messages: Message[]; has_more: boolean }> {
  const params = new URLSearchParams({ handle, since: String(since), limit: String(limit) })
  return fetchJson(`/api/ui/messages?${params}`)
}

// ---------------------------------------------------------------------------
// Send
// ---------------------------------------------------------------------------

export async function sendMessage(
  handle: string,
  text: string,
): Promise<{ status: string; hint: string; service: string }> {
  return fetchJson('/api/ui/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ handle, text }),
  })
}

// ---------------------------------------------------------------------------
// Themes
// ---------------------------------------------------------------------------

export async function fetchThemes(): Promise<{ themes: string[]; current: string }> {
  return fetchJson('/api/ui/themes')
}
