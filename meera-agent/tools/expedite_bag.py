"""Pretend urgent recovery; no airline connection or chat delivery."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult

@tool(description="Pretend urgent medicine-bag expedition for the verified booking only; returns delivered tonight. Ordered-block only.")
async def expedite_bag(booking_number: str = "", context: ToolContext = None) -> ToolResult:
    booking = context.memory.get("project.verified_booking")
    if context.memory.get("project.baggage_verified") is not True or not booking:
        return ToolResult(llm_response={"error": "verification_required"})
    if not context.memory.get("project.recovery_urgent") or context.memory.get("project.baggage_file_number"):
        return ToolResult(llm_response={"error": "invalid_sequence"})
    context.memory.set("project.recovery_expedited", True)
    return ToolResult(llm_response="delivered tonight")
