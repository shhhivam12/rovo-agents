---
name: Canary Skipped Input
description: Handle a skipped framework input with the approved canary fallback.
llm_invokable: false
---

:::ordered_block id=fallback
steps:
  - id: deliver
    utter: utter_canary_fallback
    next: END
:::
