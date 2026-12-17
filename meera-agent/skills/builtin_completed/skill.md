---
name: Canary Completed
description: Wait silently after the canary has already delivered its reply.
llm_invokable: false
---

:::ordered_block id=wait
steps:
  - id: wait
    execute_tool: listen
:::
