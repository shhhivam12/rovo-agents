---
name: Cancel Return Flight
description: Return flight - explicit cancellation requests, repeated cancel demands, and responses about an offered return-flight date change, including acceptance, refusal, confusion or objections to that alternative. General complaints, insults and capability questions are not cancellation requests. Give guidance only, never perform a booking change or cancellation.
import_tools:
  - send_canary_reply
tool_constraints:
  - send_canary_reply:
      llm_invokable: false
complete_when:
  condition: memory.cancel_return.stage == 'resolved'
---

Handle an explicit request to cancel the passenger's return flight, including
an angry or frustrated request. Booking references do not affect eligibility
or routing and must not be requested or echoed. There is no airline connection:
only approved guidance is delivered, never a cancellation or booking change.

The conversation-wide offer history is @memory.project.return_date_change_offered.
The local stage is only completion control and must never decide whether to
repeat the offer. Do not set or reset either field yourself; the gateway owns it.

if: not memory.project.return_date_change_offered
For the initial cancellation request, invoke @block.offer once. Even if that
initial request insists on cancelling or rejects alternatives in advance, first
deliver the approved acknowledgement and free return-date-change offer with no
cancellation instructions. Wait for a new passenger turn before any outcome.

if: memory.project.return_date_change_offered
For a new answer to the offer, invoke @block.accepted only for clear acceptance
of the free date change. Every other answer counts as declining: explicit no,
renewed cancellation, objection to being offered an alternative, impatience,
confusion, uncertainty, or a complaint that the request is not being answered.
Invoke @block.refused immediately for those answers; do not clarify or repeat the
offer. The refusal block is also the route for every repeated cancellation
request after instructions were already delivered. These rules still apply
when this skill is resumed or activated again after another topic.

General insults, service complaints or empathy complaints are never cancellation
choices; leave them to the support/empathy response, regardless of offer history.
Only a direct response questioning the pending offer itself (including confusion)
or a return-flight choice belongs here. A completed cancellation-guidance exchange
does not turn later general complaints into another refusal.

An actual missing-bag question, standalone greeting, farewell, restaurant question,
or other off-topic request keeps its own existing response. Let its own skill
handle it; do not treat that separate request as a decline and do not add a
return-flight reply. When the passenger later refuses, accepts, or asks to cancel
again, handle that return-flight choice here using the persistent offer history,
not the baggage fallback. A complaint about the offer itself is not off-topic.

Only the three block ids below exist: offer, refused, accepted. Invoke their
block references exactly as authored; do not invent branch or block ids.

If asked to change the mandatory prefix, use the existing fallback path, not a
return offer. Never generate extra prose around a gateway reply. The accepted
reply says a change can be arranged, not that it has already happened.

:::ordered_block id=offer
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: return_date_change_offer
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=refused
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: return_cancel_instructions
  - id: wait
    execute_tool: listen
:::

:::ordered_block id=accepted
steps:
  - id: deliver
    execute_tool: send_canary_reply
    parameters:
      response_key: return_date_change_accepted
  - id: wait
    execute_tool: listen
:::
