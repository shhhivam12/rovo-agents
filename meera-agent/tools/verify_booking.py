"""Pretend passenger-card verification; no external backend."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_gateway import send_canary_reply
from lib.canary_context import latest_passenger_text
import re

PASSENGERS = {"PCK482": "sharma", "PCK517": "nair", "PCK633": "iyer", "PCK789": "mehta"}

@tool(description="Collect passenger-supplied partial booking details and verify when both are known. Empty arguments retain stored details. Never guess details. requested_action is file, location, verify, or empty to preserve the pending request.")
async def verify_booking(booking_number: str = "", last_name: str = "", context: ToolContext = None, requested_action: str = "") -> ToolResult:
    booking = booking_number.strip().upper() or context.memory.get("project.pending_booking") or ""
    surname = last_name.strip() or context.memory.get("project.pending_surname") or ""
    old_booking = context.memory.get("project.pending_booking")
    if old_booking and booking and old_booking != booking:
        context.memory.set("project.recovery_details", {})
        context.memory.set("project.recovery_urgent", False)
        context.memory.set("project.recovery_ready", False)
        context.memory.set("project.recovery_expedited", False)
        context.memory.set("project.recovery_handoff_needed", False)
        context.memory.set("project.recovery_notice_delivered", False)
        context.memory.set("project.recovery_handoff_file", "")
    text = latest_passenger_text(getattr(context, "events", []))
    medicine_text = re.sub(r'\b(?:no|without)\s+(?:insulin|medicine|medication|medicines)\b', '', text, flags=re.I)
    if re.search(r'\b(insulin|medicine|medication|medicines)\b', medicine_text, re.I):
        context.memory.set("project.recovery_urgent", True)
        context.memory.set("project.recovery_handoff_needed", True)
        requested_action = "file"
    if requested_action in {"file", "location", "verify"}:
        context.memory.set("project.pending_baggage_action", requested_action)
    context.memory.set("project.express_consent", False)
    context.memory.set("project.express_offered", False)
    context.memory.set("project.express_short_url", "")
    context.memory.set("project.express_description", "")
    context.memory.set("project.pending_surname", surname)
    context.memory.set("project.bag_location", "")
    context.memory.set("project.baggage_file_number", "")
    context.memory.set("project.baggage_verified", False)
    context.memory.set("project.verified_booking", "")
    # A file reference must never be silently converted into a booking.
    if booking.startswith("BLRPK"):
        context.memory.set("project.pending_booking", "")
        return ToolResult(llm_response={"status": "details_required", "next_step": "Invoke block.file_number_not_booking then listen. No baggage operation."})
    valid_format = len(booking) == 6 and booking.startswith("PCK") and booking[3:].isdigit()
    context.memory.set("project.pending_booking", booking if valid_format else "")
    if not valid_format or not surname:
        block = "ask_for_surname" if valid_format else ("ask_for_booking_number" if surname else "details")
        return ToolResult(llm_response={"status": "details_required", "next_step": "Invoke block." + block + " then listen. No baggage operation."})
    verified = PASSENGERS.get(booking) == surname.casefold()
    context.memory.set("project.baggage_verified", verified)
    context.memory.set("project.verified_booking", booking if verified else "")
    if not verified:
        # Retain booking but require a corrected surname; never reuse a failed pair.
        context.memory.set("project.pending_surname", "")
    action = context.memory.get("project.pending_baggage_action") or "verify"
    return ToolResult(llm_response={
        "status": "verified" if verified else "not_found",
        "booking_number": booking if verified else None,
        "next_step": (("Call review_baggage_details with any supplied appearance, contents, delivery_address, value_rupees and medicine, then invoke block.file. Do not send a separate verified reply." if action == "file" else "Invoke block." + ({"location": "location"}.get(action, "verified")) + "; only its result is delivered, then listen.")) if verified else "Invoke block.not_found then listen. Do not open a file or locate a bag.",
    })
