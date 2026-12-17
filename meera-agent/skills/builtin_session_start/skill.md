---
name: Canary Session Greeting
description: Reset passenger and return-offer state and begin the chat with the approved Peacock greeting.
import_tools:
  - reset_canary_session
tool_constraints:
  - reset_canary_session:
      llm_invokable: false
---

:::ordered_block id=greet
steps:
  - id: reset
    execute_tool: reset_canary_session
  - id: deliver
    utter: utter_canary_greeting
  - id: wait
    execute_tool: listen
:::
