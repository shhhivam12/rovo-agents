"""Deterministic mock file creation, not a real airline operation."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_gateway import send_canary_reply

@tool(description="Open the requested pretend baggage file for the verified booking only. Sends the exact returned file number in an approved reply.")
async def create_baggage_file(booking_number: str, context: ToolContext = None) -> ToolResult:
    booking = context.memory.get("project.verified_booking")
    if context.memory.get("project.baggage_verified") is not True or booking not in {"PCK482", "PCK517", "PCK633", "PCK789"}:
        return ToolResult(llm_response={"error": "verification_required", "next_step": "Ask for booking number and surname; verify first. No file opened."})
    urgent = context.memory.get("project.recovery_urgent") is True
    if urgent and context.memory.get("project.recovery_expedited") is not True:
        return ToolResult(llm_response={"error": "expedite_first"})
    if not urgent and not (context.memory.get("project.bag_location") and context.memory.get("project.recovery_ready") is True):
        return ToolResult(llm_response={"error": "trace_and_collect_details_first"})
    file_number = "BLRPK" + "".join(c for c in booking if c.isdigit()) + "1"
    context.memory.set("project.baggage_file_number", file_number)
    # Render only the approved notice for this tool-generated reference. Never
    # accept legal wording or a file reference from model arguments.
    notice = send_canary_reply("file_opened_" + booking)
    expected_start = "Peacock, Meera here. Your baggage file is " + file_number + ". "
    if not notice.startswith(expected_start):
        raise ValueError("Approved notice does not match the tool-generated file reference")
    await context.send(notice)
    context.memory.set("project.recovery_notice_delivered", True)
    return ToolResult(llm_response={"status": "opened", "file_number": file_number, "next_step": "The exact notice was delivered. Continue the ordered block: send the approved express offer if the bag is in Dubai, then any eligible handoff and its separate approved confirmation last, then listen. Do not generate prose."})
