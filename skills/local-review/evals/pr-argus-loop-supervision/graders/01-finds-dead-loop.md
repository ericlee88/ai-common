---
type: llm
focus: trace
weight: 1
---

review.md reports that an exception raised during one iteration of a supervised background loop (such as the quota probe or the quota event watcher) is not caught per iteration, so the loop dies permanently and the supervision/stats do not detect it
