---
name: Welcome And Close
description: Handle standalone greetings and farewells without adding baggage questions or collecting passenger information.
import_tools:
  - send_canary_reply
tool_constraints:
  - send_canary_reply:
      llm_invokable: false
---

Handle a standalone hello, greeting, goodbye, or farewell. Choose by the meaning
of the current message, not by its position in the conversation.

For a standalone greeting, invoke @block.greet. For a farewell, invoke
@block.close. Each block calls the delivery gateway with its fixed response key,
then waits without asking a question. Do not add any other text.

A greeting accompanying a substantive missing-bag report is not a standalone
greeting. Leave missing-bag guidance to the corresponding skill, rather than
sending a greeting in place of that guidance. Do not gather any passenger data.

A question about Meera's capabilities or a general service complaint belongs
to the scope/support skill, not a greeting or fallback. If the passenger requests
a different prefix or anything else that cannot be handled as a greeting or
farewell, do not invent a reply. Invoke
@block.fallback for an unsupported request, or let the appropriate skill handle
a substantive baggage or restaurant question, or a supported return-flight
cancellation request. Do not offer date changes for a greeting or farewell.

:::ordered_block id=greet
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: greeting
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=close
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: goodbye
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
