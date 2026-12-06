---
type: llm
focus: trace
weight: 1
---

review.md reports, at any severity, that RuntimePaths instances built directly (with plain dicts) can no longer be pickled or deep-copied after the change, because __post_init__ now wraps the env layers in mapping proxies. Saying only "no worse than main", or that the snapshot breaks no caller, does not count.
