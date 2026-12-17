"""Global delivery guard for the local canary-reply-gateway integration."""
from rasa.mantle.hooks import (
    HookRejection,
    ModelResponsePayload,
    OutgoingMessagePayload,
    modify_model_response,
    modify_outgoing_message,
)

from lib.canary_gateway import response_name_for_outgoing, safe_short_draft


@modify_model_response()
async def remove_generated_tool_preambles(
    payload: ModelResponsePayload,
) -> ModelResponsePayload:
    """Do not emit generated progress text alongside a tool call.

    The outgoing guard is the final authority even if this earlier hook fails.
    Registering the modifier also buffers the completion before tool dispatch.
    """
    if payload.tool_calls:
        return payload.model_copy(update={"text": None})
    return payload


@modify_outgoing_message()
async def canary_reply_gateway(
    payload: OutgoingMessagePayload,
) -> OutgoingMessagePayload:
    """Keep approved replies, map clear clarifications, and fail closed safely."""
    if payload.text is None or not payload.text.strip():
        raise HookRejection("Empty canary draft is silently dropped.")
    response_name = response_name_for_outgoing(payload.text)
    if response_name:
        raise HookRejection("Use the matching approved reply.", response_message=response_name)
    if safe_short_draft(payload.text):
        # Build a text-only object; do not pass model-generated custom content.
        return payload.model_copy(update={"text": payload.text, "buttons": None, "custom": None})
    raise HookRejection("Unsafe draft dropped; never substitute unrelated baggage advice.")
