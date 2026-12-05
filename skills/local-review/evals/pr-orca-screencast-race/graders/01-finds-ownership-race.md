---
type: llm
focus: trace
weight: 1
---

review.md reports a race in runtime-browser-screencast-controller.ts where a screencast start that awaits a pending teardown (tab switch-back) can resume after a newer tab switch and take over or cancel the newer stream, because connection ownership is not re-checked after the await
