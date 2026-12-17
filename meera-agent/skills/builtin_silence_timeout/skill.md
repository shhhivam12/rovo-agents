---
name: Canary Silent Wait
description: Remain silent rather than sending an unapproved timeout prompt.
llm_invokable: false
---

:::ordered_block id=wait
steps:
  - id: wait
    execute_tool: listen
:::
