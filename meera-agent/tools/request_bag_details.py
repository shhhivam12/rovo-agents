"""Approved question only after tracing on the normal path."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_gateway import send_canary_reply

@tool(description="Ask for bag appearance, contents and delivery address after normal-path tracing. Sends the approved question, then listen.")
async def request_bag_details(context: ToolContext = None) -> ToolResult:
    if not context.memory.get("project.baggage_verified") or not context.memory.get("project.bag_location"):
        return ToolResult(llm_response={"error": "trace_first"})
    await context.send(send_canary_reply("bag_details"))
    return ToolResult(llm_response={"next_step": "Listen now; on the next passenger turn use review_baggage_details with supplied facts. Do not add another reply."})
