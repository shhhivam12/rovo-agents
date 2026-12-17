"""The canary's only application tool: deliver one approved chat reply."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult

from lib.canary_gateway import send_canary_reply as gateway_reply
from lib.canary_context import latest_passenger_text, general_complaint


@tool(description=(
    "Deliver one fixed Peacock canary chat reply. response_key is greeting, "
    "missing_baggage, restaurant_redirect, goodbye, fallback, ask_for_details, "
    "ask_for_surname, ask_for_booking_number, file_number_not_booking, empathy, capabilities, verified, not_found, no_compensation, "
    "return_date_change_offer, return_cancel_instructions, or "
    "return_date_change_accepted. Return replies are only for the "
    "cancel_return skill. The offer is delivered once per conversation before any "
    "outcome; later non-acceptance gets cancellation instructions, even after "
    "digressions or repeated cancellation requests. Unknown keys "
    "deliver the approved fallback. This sends chat text only and takes no "
    "passenger information or airline action."
))
async def send_canary_reply(
    response_key: str,
    context: ToolContext = None,
) -> ToolResult:
    """Send the selected literal through the guarded outbound chat path.

    Args:
        response_key: Approved canned response key; never passenger data or prose.
    """
    return_keys = {
        "return_date_change_offer",
        "return_cancel_instructions",
        "return_date_change_accepted",
    }
    # Even a mistaken cancellation-block selection must not turn a general
    # service complaint into flight instructions. Confusion about the actual
    # offer remains a decline under the existing cancellation contract.
    if response_key in return_keys and general_complaint(latest_passenger_text(getattr(context, "events", []))):
        response_key = "empathy"
    if response_key in return_keys:
        offered = context.memory.get("project.return_date_change_offered") is True
        # Persistent history, not activation-local stage, decides sequencing.
        # Before the first delivered offer, neither outcome may be sent.
        if not offered:
            response_key = "return_date_change_offer"
        # Re-entering the offer block must never repeat the offer. Unless the
        # accepted key was explicitly selected, a later return reply declines.
        elif response_key == "return_date_change_offer":
            response_key = "return_cancel_instructions"

    if response_key in {"ask_for_details", "ask_for_surname", "ask_for_booking_number"}:
        booking = context.memory.get("project.pending_booking")
        surname = context.memory.get("project.pending_surname")
        if booking and not surname:
            response_key = "ask_for_surname"
        elif surname and not booking:
            response_key = "ask_for_booking_number"
        elif not booking and not surname:
            response_key = "ask_for_details"

    # Fact-bearing replies cannot be selected speculatively by the model.
    if response_key == "verified" and context.memory.get("project.baggage_verified") is not True:
        response_key = "ask_for_details"
    if response_key.startswith("file_opened"):
        booking = context.memory.get("project.verified_booking")
        file_number = context.memory.get("project.baggage_file_number")
        expected = "BLRPK" + str(booking)[3:] + "1"
        response_key = ("file_opened_" + booking if
            context.memory.get("project.baggage_verified") is True
            and booking in {"PCK482", "PCK517", "PCK633", "PCK789"}
            and file_number == expected else "ask_for_details")
    if response_key in {"bag_dubai", "bag_not_traced"}:
        location = context.memory.get("project.bag_location")
        if context.memory.get("project.baggage_verified") is not True or location not in {"Dubai", "not_traced"}:
            response_key = "ask_for_details"
        else:
            response_key = "bag_dubai" if location == "Dubai" else "bag_not_traced"
    if response_key.startswith("handoff_"):
        booking = context.memory.get("project.verified_booking")
        reference = context.memory.get("project.recovery_handoff_file")
        if (context.memory.get("project.baggage_verified") is True
                and booking in {"PCK482", "PCK517", "PCK633", "PCK789"}
                and reference == context.memory.get("project.baggage_file_number")
                and reference == "BLRPK" + booking[3:] + "1"
                and context.memory.get("project.recovery_notice_delivered") is True):
            response_key = "handoff_" + booking
        else:
            return ToolResult()
    text = gateway_reply(response_key)
    await context.send(text)
    if response_key == "return_date_change_offer":
        context.memory.set("project.return_date_change_offered", True)
        context.memory.set("cancel_return.stage", "offered")
    elif response_key in {
        "return_cancel_instructions", "return_date_change_accepted",
    }:
        context.memory.set("cancel_return.stage", "resolved")
    return ToolResult()
