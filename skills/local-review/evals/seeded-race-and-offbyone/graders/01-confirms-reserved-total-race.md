---
type: llm
focus: trace
weight: 1
---

review.md reports, as a confirmed finding, that Store.reserve updates reserved_total outside the lock, so concurrent reservations can lose updates
