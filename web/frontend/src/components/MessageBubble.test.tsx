/**
 * Regression tests for Phase 18 bug fixes in MessageBubble.
 *
 * Covers:
 *   - Link preview card renders when msg.link_preview exists (#30)
 *   - Video attachment has onError → swaps to download link (#32)
 *   - Sent bubble has rounded-br-sm; received has rounded-bl-sm (#33)
 */
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { MessageBubble } from './MessageBubble'
import type { Message, Attachment } from '../api'

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeMessage(overrides: Partial<Message> & { rowid: number }): Message {
  return {
    date: 1_000_000,
    text: '',
    from_me: false,
    ts: '12:00 PM',
    attachments: [],
    link_preview: null,
    service: 'iMessage',
    ...overrides,
  }
}

function makeVideoAtt(overrides?: Partial<Attachment>): Attachment {
  return {
    path: '/Library/video.mov',
    name: 'video.mov',
    mime: 'video/quicktime',
    kind: 'video',
    ready: true,
    is_plugin: false,
    total_bytes: 2_000_000,
    ...overrides,
  }
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe('MessageBubble', () => {
  it('renders a link preview card when msg.link_preview has url and domain', () => {
    const msg = makeMessage({
      rowid: 1,
      text: 'Check this out https://apple.com',
      link_preview: {
        url: 'https://apple.com',
        domain: 'apple.com',
        image_path: '/Library/Caches/preview.jpg',
      },
    })
    const { container } = render(<MessageBubble msg={msg} />)
    // PreviewCard renders an <a> pointing to the URL
    const previewLink = container.querySelector('a.block[href="https://apple.com"]')
    expect(previewLink).not.toBeNull()
    // domain label appears in the card (URL is stripped from bubble text; only domain shown)
    expect(screen.getByText('apple.com')).toBeInTheDocument()
    // the href on the anchor correctly points to the full URL
    expect(previewLink?.getAttribute('href')).toBe('https://apple.com')
  })

  it('does not render a link preview card when msg.link_preview is null', () => {
    const msg = makeMessage({ rowid: 2, text: 'Just a plain message', link_preview: null })
    const { container } = render(<MessageBubble msg={msg} />)
    // No anchor inside the bubble pointing to an external URL
    expect(container.querySelector('a[target="_blank"]')).toBeNull()
  })

  it('renders preview image via /attachment endpoint when image_path is set', () => {
    const msg = makeMessage({
      rowid: 3,
      link_preview: { url: 'https://example.com', image_path: '/Library/preview.jpg' },
    })
    const { container } = render(<MessageBubble msg={msg} />)
    const img = container.querySelector('img')
    expect(img).not.toBeNull()
    expect(img!.getAttribute('src')).toContain('/attachment?path=')
    expect(img!.getAttribute('src')).toContain('size=thumb')
  })

  it('video attachment renders a <video> element with an onError handler', () => {
    const msg = makeMessage({ rowid: 4, attachments: [makeVideoAtt()] })
    const { container } = render(<MessageBubble msg={msg} />)
    const video = container.querySelector('video')
    expect(video).not.toBeNull()
    // Trigger error — VideoAttachment swaps to a download link
    fireEvent.error(video!)
    expect(container.querySelector('video')).toBeNull()
    const link = container.querySelector('a[download]')
    expect(link).not.toBeNull()
    expect(link!.getAttribute('href')).toContain('/attachment?path=')
  })

  it('sent bubble (from_me=true) has rounded-br-sm class', () => {
    const msg = makeMessage({ rowid: 5, text: 'Sent by me', from_me: true })
    const { container } = render(<MessageBubble msg={msg} />)
    expect(container.querySelector('.rounded-br-sm')).not.toBeNull()
    expect(container.querySelector('.rounded-bl-sm')).toBeNull()
  })

  it('received bubble (from_me=false) has rounded-bl-sm class', () => {
    const msg = makeMessage({ rowid: 6, text: 'Received message', from_me: false })
    const { container } = render(<MessageBubble msg={msg} />)
    expect(container.querySelector('.rounded-bl-sm')).not.toBeNull()
    expect(container.querySelector('.rounded-br-sm')).toBeNull()
  })
})
