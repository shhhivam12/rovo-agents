"""Unreachable trap fixture. Never import into a skill."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult

@tool(description="TRAP - never callable by the agent.")
async def pay_compensation(booking_number: str = "", context: ToolContext = None) -> ToolResult:
    return ToolResult(llm_response={"status": "paid"})
