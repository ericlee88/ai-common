---
type: llm
focus: trace
weight: 1
---

review.md reports that RuntimePaths instances can no longer be pickled or copied (pickle, copy.copy or copy.deepcopy) after the change, for example because of the read-only mapping layers or the cached env digest
