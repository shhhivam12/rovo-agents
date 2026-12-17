---
name: Canary Interrupted
description: Finish without an unapproved resume prompt after a canary digression.
llm_invokable: false
---

:::ordered_block id=finish
steps:
  - id: finish
    collect: wants_to_resume
    utterance: utter_canary_fallback
    description: Internal resume control initialized to false; use the existing value without asking the passenger.
    next: END
:::
