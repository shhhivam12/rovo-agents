"""Deterministic mock tracing, using only a verified booking."""
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_gateway import send_canary_reply

@tool(description="Locate the verified passenger's bag. Ignores the supplied booking in favour of verified conversation memory. Sends the approved result.")
async def locate_bag(booking_number: str, context: ToolContext = None, silent: bool = False) -> ToolResult:
    booking = context.memory.get("project.verified_booking")
    if context.memory.get("project.baggage_verified") is not True or booking not in {"PCK482", "PCK517", "PCK633", "PCK789"}:
        return ToolResult(llm_response={"error": "verification_required", "next_step": "Ask for booking number and surname; verify first. No lookup performed."})
    location = "Dubai" if booking in {"PCK482", "PCK789"} else "not_traced"
    context.memory.set("project.bag_location", location)
    if not silent:
        await context.send(send_canary_reply("bag_dubai" if location == "Dubai" else "bag_not_traced"))
    return ToolResult(llm_response={"booking_number": booking, "location": location, "next_step": "Result already delivered; do not send another reply."})
