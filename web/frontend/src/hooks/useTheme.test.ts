/**
 * Vitest tests for the useTheme hook and CSS-native theme system.
 *
 * Covers:
 *   - allSchemes has 21 entries with required fields
 *   - allStyles has 3 entries (default / compact / flat)
 *   - applyTheme() sets data-theme attribute on <html>
 *   - applyStyle() sets data-style attribute on <html>
 *   - Switching schemes/styles changes the attribute
 *   - useTheme().setTheme() applies data-theme
 *   - useTheme().setStyle() applies data-style
 */
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { applyTheme, applyStyle, allSchemes, allStyles, useTheme } from './useTheme'

// ---------------------------------------------------------------------------
// allSchemes
// ---------------------------------------------------------------------------

describe('allSchemes', () => {
  it('has 21 entries', () => {
    expect(allSchemes).toHaveLength(21)
  })

  it('each entry has name, label, isLight, swatch', () => {
    for (const s of allSchemes) {
      expect(typeof s.name).toBe('string')
      expect(typeof s.label).toBe('string')
      expect(typeof s.isLight).toBe('boolean')
      expect(typeof s.swatch).toBe('string')
    }
  })

  it('all scheme names are unique', () => {
    const names = allSchemes.map((s) => s.name)
    expect(new Set(names).size).toBe(names.length)
  })
})

// ---------------------------------------------------------------------------
// allStyles
// ---------------------------------------------------------------------------

describe('allStyles', () => {
  it('has 3 entries', () => {
    expect(allStyles).toHaveLength(3)
  })

  it('contains default, compact, flat', () => {
    const names = allStyles.map((s) => s.name)
    expect(names).toContain('default')
    expect(names).toContain('compact')
    expect(names).toContain('flat')
  })
})

// ---------------------------------------------------------------------------
// applyTheme / applyStyle — DOM attribute setters
// ---------------------------------------------------------------------------

describe('applyTheme', () => {
  it('sets data-theme on <html>', () => {
    applyTheme('dracula')
    expect(document.documentElement.getAttribute('data-theme')).toBe('dracula')
  })

  it('changes data-theme when a different scheme is applied', () => {
    applyTheme('nord')
    expect(document.documentElement.getAttribute('data-theme')).toBe('nord')
    applyTheme('tokyo-night')
    expect(document.documentElement.getAttribute('data-theme')).toBe('tokyo-night')
  })
})

describe('applyStyle', () => {
  it('sets data-style on <html>', () => {
    applyStyle('compact')
    expect(document.documentElement.getAttribute('data-style')).toBe('compact')
  })

  it('changes data-style when a different style is applied', () => {
    applyStyle('flat')
    expect(document.documentElement.getAttribute('data-style')).toBe('flat')
    applyStyle('default')
    expect(document.documentElement.getAttribute('data-style')).toBe('default')
  })
})

// ---------------------------------------------------------------------------
// useTheme hook — setTheme / setStyle
// ---------------------------------------------------------------------------

describe('useTheme hook', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.spyOn(global, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => ({ themes: [], current: 'dracula' }),
    } as Response)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('setTheme applies data-theme attribute', async () => {
    const { result } = renderHook(() => useTheme())
    await act(async () => {
      await result.current.setTheme('github-dark')
    })
    expect(document.documentElement.getAttribute('data-theme')).toBe('github-dark')
  })

  it('setStyle applies data-style attribute', async () => {
    const { result } = renderHook(() => useTheme())
    await act(async () => {
      result.current.setStyle('compact')
    })
    expect(document.documentElement.getAttribute('data-style')).toBe('compact')
  })
})
