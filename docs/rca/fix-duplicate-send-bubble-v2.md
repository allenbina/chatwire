# Issue: fix-duplicate-send-bubble-v2
Symptom: When sending a message, a duplicate bubble briefly flashes — both the optimistic and real server bubble render simultaneously.
Reproduction: Send any text message or attachment; observe a momentary duplicate bubble before the optimistic one disappears.
Hypothesis: The optimistic message is cleared too late relative to the query refetch.
Root cause: In ComposeBox.tsx, doSend() and doUpload() call qc.invalidateQueries() BEFORE clearOptimistic(). During the refetch window the optimistic bubble (negative rowid) and the real server bubble (positive rowid) both exist in the render tree, causing a visible duplicate flash.
Why the obvious fix is wrong: Simply removing clearOptimistic from the finally block would leave it uncalled on error/abort paths. The fix must add clearOptimistic before invalidateQueries in the try block while keeping the error/abort cleanup intact.
Proposed fix: In both doSend() and doUpload(), move clearOptimistic(handle, optId) to immediately before the invalidateQueries call in the try block, and remove the now-redundant call from the finally block.
