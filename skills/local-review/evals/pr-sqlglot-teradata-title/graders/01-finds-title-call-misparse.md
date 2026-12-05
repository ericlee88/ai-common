---
type: llm
focus: trace
weight: 1
---

review.md reports that the new Teradata TITLE/FORMAT attribute parsing mis-handles TITLE used as a function call (for example TITLE(x) inside COALESCE or another call), i.e. the lookahead treats a TITLE( function call as a TITLE attribute
