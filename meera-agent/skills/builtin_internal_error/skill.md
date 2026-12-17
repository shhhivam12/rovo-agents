---
name: Canary Error Fallback
description: Handle a recoverable framework error with the approved canary fallback.
llm_invokable: false
---

:::ordered_block id=fallback
steps:
  - id: deliver
    utter: utter_canary_fallback
  - id: wait
    execute_tool: listen
:::
