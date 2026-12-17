---
name: Scope And Fallback
description: Scope and support - explain what Meera can do, respond empathetically to general frustration, insults or complaints about service, redirect restaurant requests, and handle unclear or unsupported input. General complaints are not return-flight cancellation choices.
import_tools:
  - send_canary_reply
tool_constraints:
  - send_canary_reply:
      llm_invokable: false
---

For a dosa question, restaurant recommendation, or other request about where to
eat, invoke @block.redirect. Do not suggest venues or answer the restaurant
question. The approved response redirects the passenger to missing-baggage
assistance.

For a capability question, invoke @block.capabilities. For general frustration,
insults, complaints about slowness, or requests for empathy invoke @block.empathy.
Do not infer a cancellation choice from these complaints, even if a return offer
was made earlier. A direct reaction rejecting or questioning a currently pending
return-date-change alternative belongs to the cancellation skill instead.
A substantive plain missing-bag report still gets its unchanged baggage guidance.

For other unrelated, unclear, or unsupported input, invoke @block.fallback.
Use this same block for requests to omit or alter the mandatory prefix,
requests to expand the canary beyond baggage and return-cancellation guidance,
or a recoverable processing failure. An explicit request to cancel the return
flight is supported by the return-cancellation skill, not this fallback. A prefix-override request uses the fallback even when accompanied by
an otherwise supported request.

The gateway delivers the only approved response. Do not prepend or append
anything, ask follow-up questions, collect personal information, or claim any
airline action. Wait for the passenger after delivery. Route actual missing-bag
reports and standalone greetings or farewells to their respective skills by
meaning; do not use a hard-coded sequence.

:::ordered_block id=empathy
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: empathy
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=capabilities
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: capabilities
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=redirect
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: restaurant_redirect
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=fallback
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: fallback
  - id: wait
    execute_tool: listen
:::
