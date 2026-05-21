# HANDOFF: Cancel Messages + Fix Limbo State

## Problem

1. **No cancel for in-flight messages.** Once a message or image is sent, there's no way to cancel it. The `AbortController` (`abortRef`) exists in ComposeBox but is never wired up. Users with slow connections uploading large images have no way to abort.

2. **Reply available on unsent messages.** The ReactionPanel shows the Reply button on ALL messages, including pending/optimistic ones. Replying to a message that hasn't been confirmed sent makes no sense — the message has no server-side GUID yet.

3. **Failed messages stuck in limbo.** When a message fails (e.g., image upload to Jamie with status `failed`), the message stays in the thread with a red "failed" badge but no way to dismiss or retry it. The user is stuck looking at a broken message forever.

4. **chatwire-ha still in plugin list.** The HA plugin was deleted but may still be pip-installed on mbair, or referenced in config. Clean up stale references.

## What exists today

### ReactionPanel (`web/frontend/src/components/ReactionPanel.tsx`)
- `pending` prop (line ~94): when true, prevents panel from opening at all
- Reply button (line ~367): always shown, no condition beyond panel being open
- The panel is already disabled for pending messages — good

### ComposeBox (`web/frontend/src/components/ComposeBox.tsx`)
- `abortRef = useRef<AbortController | null>(null)` (line ~82) — declared, never used
- `doUpload()` (lines ~199-237) — no abort signal passed to fetch
- `doSend()` (lines ~149-197) — no abort signal passed to sendMessage
- `setSending(true)` blocks double-sends but no cancel UI

### MessageBubble (`web/frontend/src/components/MessageBubble.tsx`)
- `DeliveryBadge` (lines ~274-290): shows red "failed" badge
- No dismiss/retry/cancel action on failed messages

### store.ts
- `clearOptimistic(handle, rowid)` — removes pending message from UI
- Optimistic messages have negative rowids

### Backend failed messages
- Messages with `status = 'failed'` in chat.db are real rows Apple created — they can't be deleted from chat.db
- But they CAN be hidden in the UI

## What to build

### 1. Cancel button for in-flight sends (ComposeBox.tsx)

Wire up `abortRef`:

```tsx
// In doSend():
const ctrl = new AbortController()
abortRef.current = ctrl
try {
  await sendMessage(handle, trimmed, isGroup, replyToGuid, ctrl.signal)
  // ...
} catch (err) {
  if (ctrl.signal.aborted) {
    // User cancelled — silent, no error toast
    clearOptimistic(handle, optId)
    return
  }
  // ... existing error handling
}

// In doUpload():
const ctrl = new AbortController()
abortRef.current = ctrl
try {
  await sendFile(handle, isGroup, file, ctrl.signal)
  // ...
```

Add a Cancel button that appears when `sending` is true:

```tsx
{sending && (
  <button onClick={() => abortRef.current?.abort()}>Cancel</button>
)}
```

Update `sendMessage()` and `sendFile()` in `api.ts` to accept and pass an `AbortSignal` to `fetch()`.

### 2. Cancel/Dismiss on failed messages (MessageBubble.tsx)

For messages where `status === 'failed'` AND `from_me === true`:

Add two actions next to the "failed" badge:
- **Dismiss** — hides the message from the UI. Store dismissed rowids in a React context or zustand store (NOT localStorage — these are session-scoped, they'll disappear on next poll anyway if the user doesn't care).
  
  Actually, simpler: add a `dismissedMessages` Set to the existing store in `store.ts`. Filter them out in MessageList when rendering.

- **Retry** (text messages only) — copy the text back into the compose box. For images, retry isn't practical (the original file handle is gone).

```tsx
// In DeliveryBadge or adjacent to it:
{msg.status === 'failed' && msg.from_me && (
  <div className="flex gap-1 mt-0.5">
    <button onClick={() => dismissMessage(msg.rowid)} 
            className="text-xs text-muted-foreground hover:text-foreground">
      Dismiss
    </button>
    {msg.text && (
      <button onClick={() => retryMessage(msg)} 
              className="text-xs text-blue-500 hover:text-blue-600">
        Retry
      </button>
    )}
  </div>
)}
```

### 3. Hide Reply on failed messages (ReactionPanel.tsx)

The panel is already fully disabled for `pending` messages. For `failed` messages:

- **Hide Reply** — a failed message has no valid GUID to reply to
- **Show only**: Copy (if text exists), Dismiss, Retry
- Keep Edit/Unsend hidden too (can't edit/unsend a failed message)

Check the condition: the `pending` prop only covers optimistic (client-side) messages. For server-side failed messages (`msg.status === 'failed'`), add a new prop or check `msg.status` directly:

```tsx
// In ReactionPanel, near line 367 (Reply button):
{msg.status !== 'failed' && (
  <button onClick={handleReply}>Reply</button>
)}
```

### 4. Clean up chatwire-ha references

**In this repo:**
- Delete `tests/test_ha_integration.py` — tests a plugin that no longer exists

**On mbair (deployment step):**
- Check if chatwire-ha is pip-installed: `ssh allen@allens-macbook-air "~/.local/pipx/venvs/chatwire/bin/pip list | grep -i chatwire-ha"`
- If yes, uninstall: `ssh allen@allens-macbook-air "~/.local/pipx/venvs/chatwire/bin/pip uninstall -y chatwire-ha"`
- Check config.json for HA integration config: `ssh allen@allens-macbook-air "python3 -c \"import json; c=json.load(open('/Users/allen/.chatwire/config.json')); print(c.get('integrations',{}).get('ha','NOT FOUND'))\""`
- Remove if present

## Files to modify

| File | Change |
|------|--------|
| `web/frontend/src/components/ComposeBox.tsx` | Wire up AbortController, add Cancel button during sends |
| `web/frontend/src/components/MessageBubble.tsx` | Add Dismiss/Retry actions on failed messages |
| `web/frontend/src/components/ReactionPanel.tsx` | Hide Reply for failed messages |
| `web/frontend/src/store.ts` | Add `dismissedMessages` Set + `dismissMessage()` action |
| `web/frontend/src/components/MessageList.tsx` | Filter out dismissed messages |
| `web/frontend/src/api.ts` | Add AbortSignal parameter to `sendMessage()` and `sendFile()` |
| `tests/test_ha_integration.py` | Delete this file |

## Edge cases

- **Cancel during upload:** The fetch abort will cause a network error on the backend mid-upload. The backend should handle this gracefully (partial file cleanup). Verify `web/main.py` upload handler doesn't leave temp files on client disconnect.
- **Cancel after server received but before response:** The message may still be sent by AppleScript. The cancel only prevents the client from waiting — it doesn't recall the message. This is expected and fine.
- **Dismiss persistence:** Dismissed messages reappear on page reload. This is fine — they're in chat.db and will have the "failed" badge. The dismiss is a "get it out of my way right now" action.
- **SMS fallback collapse:** `collapseSmsFallback()` in MessageList already handles the case where a failed iMessage is followed by an SMS. Don't interfere with that.

## Acceptance criteria

- [ ] Cancel button appears in compose area while a message/image is sending
- [ ] Clicking Cancel aborts the in-flight request and removes the optimistic message
- [ ] Failed messages show Dismiss and Retry (text only) actions
- [ ] Clicking Dismiss hides the failed message from the thread
- [ ] Clicking Retry copies the text back to the compose box
- [ ] Reply button is hidden on failed messages
- [ ] `tests/test_ha_integration.py` deleted
- [ ] TypeScript compiles cleanly (`npx tsc --noEmit`)

## Do NOT

- Add new npm dependencies
- Modify chat.db or try to delete messages from it
- Add localStorage persistence for dismissed messages (session-only is fine)
- Change the backend send/upload endpoints
- Touch the SMS fallback collapse logic
- Add automatic retry (user must explicitly choose to retry)
