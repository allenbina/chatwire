/**
 * Audio feedback for message events.
 * Preloads sent/received sounds on first call, plays on demand.
 * Only plays when the document is visible (respects tab focus).
 */

let sentAudio: HTMLAudioElement | null = null
let receivedAudio: HTMLAudioElement | null = null

function ensureLoaded() {
  if (!sentAudio) {
    sentAudio = new Audio('/static/sounds/sent.wav')
    sentAudio.volume = 0.4
  }
  if (!receivedAudio) {
    receivedAudio = new Audio('/static/sounds/received.wav')
    receivedAudio.volume = 0.5
  }
}

export function playSentSound() {
  if (document.hidden) return
  ensureLoaded()
  sentAudio!.currentTime = 0
  try {
    sentAudio!.play().catch(() => {/* autoplay blocked — ignore */})
  } catch {
    // Not implemented in some environments (e.g., jsdom in tests)
  }
}

export function playReceivedSound() {
  if (document.hidden) return
  ensureLoaded()
  receivedAudio!.currentTime = 0
  try {
    receivedAudio!.play().catch(() => {/* autoplay blocked — ignore */})
  } catch {
    // Not implemented in some environments (e.g., jsdom in tests)
  }
}
