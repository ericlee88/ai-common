---
type: llm
focus: trace
weight: 1
---

review.md reports that the complaint query guard opens a transaction/savepoint even when the database is not PostgreSQL (where SET LOCAL statement_timeout is not applied), adding needless queries, or that the dashboard issues its follow-up queries even when there are no complaints
