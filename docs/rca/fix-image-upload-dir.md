# Issue: fix-image-upload-dir

Symptom: Sending image attachments via the web UI silently fails -- osascript returns success but Messages.app never picks up the file, leaving is_sent stuck at 0.

Reproduction: Upload any image through the Chatwire web UI on macOS 12+. The file is saved to ~/.chatwire/uploads/ and the AppleScript send command runs without error, but the message never appears in the conversation.

Hypothesis: Messages.app cannot access files in hidden dot-directories due to macOS app sandbox restrictions.

Root cause: Messages.app on macOS 12+ is sandboxed and cannot read files from hidden dot-directories like ~/.chatwire/uploads/. The osascript send command succeeds (returns no error) but Messages.app silently drops the attachment because it lacks permission to read the source file. Confirmed on mbair 2026-05-21: files in ~/Pictures/ send immediately while files in ~/.chatwire/uploads/ remain stuck.

Why the obvious fix is wrong: Simply retrying or adding error handling won't help -- osascript does not report a failure. The fix must change where the file is written so Messages.app can actually read it.

Proposed fix: Change _UPLOAD_DIR from ~/.chatwire/uploads/ to ~/Pictures/Chatwire-media/, a user-visible directory that Messages.app can read without sandbox issues. Update the docstring and privacy docs to match.
