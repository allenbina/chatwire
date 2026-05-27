# Issue: fix-duplicate-send-bubble
Symptom: Duplicate message bubble flashes briefly when sending a message
Reproduction: Send any text message or attachment; observe a momentary duplicate bubble
Hypothesis: Optimistic message and real server message coexist in the render window
Root cause: In doSend() and doUpload(), clearOptimistic runs AFTER invalidateQueries, so the refetch returns the real message while the optimistic one is still present
Why the obvious fix is wrong: Simply removing clearOptimistic from finally would break abort/error paths that rely on it
Proposed fix: Move clearOptimistic(handle, optId) to before the invalidateQueries call in both doSend and doUpload try blocks; leave the finally block call as a harmless idempotent no-op
