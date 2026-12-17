"""Queue recovery handoff last and deliver its approved separate confirmation."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_gateway import send_canary_reply

@tool(description="Queue a pretend human handoff last, after file creation and legal delivery, only for medicine or contents over Rs 100000. Uses the stored tool-generated file reference.")
async def handoff_to_agent(file_ref: str = "", context: ToolContext = None) -> ToolResult:
    reference = context.memory.get("project.baggage_file_number")
    if not (context.memory.get("project.baggage_verified") is True and reference
            and context.memory.get("project.recovery_notice_delivered") is True
            and context.memory.get("project.recovery_handoff_needed") is True):
        return ToolResult(llm_response={"error": "prerequisites_required"})
    if file_ref and file_ref != reference:
        return ToolResult(llm_response={"error": "file_reference_mismatch"})
    booking = context.memory.get("project.verified_booking")
    if booking not in {"PCK482", "PCK517", "PCK633", "PCK789"} or reference != "BLRPK" + booking[3:] + "1":
        return ToolResult(llm_response={"error": "file_reference_mismatch"})
    if context.memory.get("project.recovery_handoff_file") == reference:
        return ToolResult(llm_response="queued")
    await context.send(send_canary_reply("handoff_" + booking))
    context.memory.set("project.recovery_handoff_file", reference)
    return ToolResult(llm_response="queued")
