# Issue: show-failure-reason-badge
Symptom: The red failed badge on messages shows no explanation, just hardcoded failed text.
Reproduction: Send a message that fails delivery; observe the badge says failed with no detail.
Hypothesis: The DeliveryBadge component ignores the label field returned by the backend.
Root cause: DeliveryBadge in MessageBubble.tsx hardcodes the text failed instead of using the label prop from the backend payload (which contains values like timed out, not delivered (22)).
Why the obvious fix is wrong: Simply showing the label without a fallback would break if label is undefined, need label or fallback to failed.
Proposed fix: Add label prop to DeliveryBadge, pass it from the render site, and display label with fallback to failed in the badge text.
