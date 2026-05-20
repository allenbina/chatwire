# HANDOFF: Image Preview in Compose Area + Send Fixes

## Problem

When the user clicks the image attachment button (ImagePlus) and selects a file, the file is **immediately uploaded and sent** with no preview. The user wants:

1. **Staged preview** — after selecting a file, show a thumbnail in the compose area with an X to cancel. Do NOT send yet.
2. **Send on user action** — only upload when the user clicks Send or presses Enter.
3. **Cancel support** — X button removes the staged file. If already uploading, support aborting.
4. **Reply gating** — already handled. `ReactionPanel` gates on `pending` prop, so reply button is disabled for optimistic messages. No changes needed here.

## File to modify

**`/home/mediafront/git/chatwire/web/frontend/src/components/ComposeBox.tsx`**

This is the ONLY file that needs changes. Everything is self-contained here.

## Current state (already partially edited)

Lines 14-17: imports already updated — `useCallback` added, `X` icon imported from lucide-react.

Lines 78-95: state and helpers already added:
```tsx
const [stagedFile, setStagedFile] = useState<File | null>(null)
const [stagedPreview, setStagedPreview] = useState<string | null>(null)
const abortRef = useRef<AbortController | null>(null)

const clearStagedFile = useCallback(() => { ... }, [stagedPreview])
```

These are already in the file. **Do not re-add them.** Build on them.

## What to change

### 1. `handleFileChange` (line 238-241) — stage instead of send

Currently:
```tsx
function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
  const file = e.target.files?.[0]
  if (file) doUpload(file)
}
```

Change to: stage the file + generate a preview URL. Do NOT call `doUpload`.

```tsx
function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
  const file = e.target.files?.[0]
  if (!file) return
  // Revoke any previous preview
  if (stagedPreview) URL.revokeObjectURL(stagedPreview)
  setStagedFile(file)
  setStagedPreview(file.type.startsWith('image/') ? URL.createObjectURL(file) : null)
}
```

### 2. `doSend` (line 142) — handle staged file

When Send is pressed and there's a staged file, call `doUpload` instead. Modify `doSend`:

```tsx
async function doSend() {
  // If there's a staged file, send it instead of text
  if (stagedFile) {
    const file = stagedFile
    clearStagedFile()
    doUpload(file)
    return
  }

  const trimmed = text.trim()
  if (!trimmed || sending) return
  // ... rest unchanged
}
```

### 3. Send button — enable when staged file exists

Line 374: currently `disabled={!text.trim() || sending}`. Change to:

```tsx
disabled={(!text.trim() && !stagedFile) || sending}
```

### 4. Enter key — also send staged file

Line 225-228: `handleKeyDown` calls `doSend()` on Enter. This already works because `doSend` will check for `stagedFile` first (from change #2).

### 5. Staged file preview banner — add above the compose border div

Add ABOVE the main compose `<div className="flex items-end gap-2 ...">` (line 283), BELOW the reply banner. This shows when a file is staged but not yet sent:

```tsx
{/* Staged attachment preview */}
{stagedFile && (
  <div className="mb-2 flex items-center gap-3 rounded-md border border-border bg-muted px-3 py-2">
    {stagedPreview ? (
      <img
        src={stagedPreview}
        alt={stagedFile.name}
        className="h-16 w-16 rounded object-cover flex-shrink-0"
      />
    ) : (
      <div className="h-16 w-16 rounded bg-muted-foreground/10 flex items-center justify-center flex-shrink-0">
        <ImagePlus className="h-6 w-6 text-muted-foreground" />
      </div>
    )}
    <div className="flex-1 min-w-0">
      <p className="text-sm font-medium text-foreground truncate">{stagedFile.name}</p>
      <p className="text-xs text-muted-foreground">
        {(stagedFile.size / 1024).toFixed(0)} KB — press Send to upload
      </p>
    </div>
    <button
      type="button"
      onClick={clearStagedFile}
      className="flex-shrink-0 p-1 rounded hover:bg-muted-foreground/10 transition-colors"
      aria-label="Remove attachment"
    >
      <X className="h-4 w-4 text-muted-foreground" />
    </button>
  </div>
)}
```

### 6. `doUpload` — add abort support

Modify `doUpload` (line 184) to use an AbortController. This isn't strictly required for MVP but the `abortRef` is already in state:

In `sendFile` call at line 211, the current API doesn't accept a signal. That's fine — skip abort for now, the X button on the preview (before sending) is the primary cancel. The abort controller is a future enhancement.

### 7. Clean up preview URL on unmount

Add a cleanup effect after `clearStagedFile`:

```tsx
// Revoke staged preview URL on unmount
useEffect(() => {
  return () => {
    if (stagedPreview) URL.revokeObjectURL(stagedPreview)
  }
}, [stagedPreview])
```

## Summary of changes (in order of the file)

1. **Lines 238-241**: `handleFileChange` — stage file instead of uploading
2. **Lines 142-144**: `doSend` — check for staged file first, call doUpload if present
3. **Line 374**: Send button disabled logic — also enable when `stagedFile` exists
4. **Before line 283**: Add staged file preview banner JSX
5. **After line 95**: Add cleanup effect for preview URL

## Acceptance criteria

- [ ] Clicking ImagePlus and selecting a file shows a thumbnail preview in the compose area
- [ ] Preview has an X button that removes the staged file
- [ ] File is only sent when user clicks Send or presses Enter
- [ ] Non-image files show a placeholder icon instead of thumbnail
- [ ] File name and size displayed in preview
- [ ] After send, preview is cleared
- [ ] No TypeScript errors (`npx tsc --noEmit` from web/frontend/)
- [ ] Existing text sending still works

## Do NOT

- Modify any other files
- Add new dependencies
- Change the `sendFile` API function
- Touch `ReactionPanel` or `MessageBubble` (reply gating already works)
- Add abort controller to the API layer (future enhancement)
- Create new component files — keep it all in ComposeBox.tsx

## How to verify

```bash
cd /home/mediafront/git/chatwire/web/frontend
npx tsc --noEmit
```
