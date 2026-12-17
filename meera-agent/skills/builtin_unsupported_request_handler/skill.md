---
name: Canary Unsupported Input
description: Use the approved fallback when no planned canary skill can handle the input.
routing:
  is_default: true
---

:::ordered_block id=fallback
steps:
  - id: deliver
    utter: utter_canary_fallback
  - id: wait
    execute_tool: listen
:::
