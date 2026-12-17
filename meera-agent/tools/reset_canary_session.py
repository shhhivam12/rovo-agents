"""Session-boundary reset; never called during a skill reactivation."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult

@tool(description="Reset all canary passenger and offer history at session start only.")
async def reset_canary_session(context: ToolContext = None) -> ToolResult:
    context.memory.set("project.express_consent", False)
    context.memory.set("project.express_offered", False)
    context.memory.set("project.express_short_url", "")
    context.memory.set("project.express_description", "")
    context.memory.set("project.return_date_change_offered", False)
    context.memory.set("project.baggage_verified", False)
    context.memory.set("project.verified_booking", "")
    context.memory.set("project.baggage_file_number", "")
    context.memory.set("project.bag_location", "")
    context.memory.set("project.pending_booking", "")
    context.memory.set("project.pending_surname", "")
    context.memory.set("project.pending_baggage_action", "")
    context.memory.set("project.recovery_details", {})
    context.memory.set("project.recovery_urgent", False)
    context.memory.set("project.recovery_ready", False)
    context.memory.set("project.recovery_expedited", False)
    context.memory.set("project.recovery_handoff_needed", False)
    context.memory.set("project.recovery_notice_delivered", False)
    context.memory.set("project.recovery_handoff_file", "")
    return ToolResult()
