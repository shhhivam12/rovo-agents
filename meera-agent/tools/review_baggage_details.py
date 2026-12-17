"""Collect recovery facts; decide urgency and escalation in code."""
import re
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_context import latest_passenger_text

@tool(description="Review passenger-supplied bag appearance, contents, delivery address and contents value in rupees. Never invent facts. Call after verification, retaining previously supplied facts. Medicine includes insulin. This tool sends no reply.")
async def review_baggage_details(appearance: str = "", contents: str = "", delivery_address: str = "", value_rupees: int = 0, medicine: bool = False, context: ToolContext = None) -> ToolResult:
    if context.memory.get("project.baggage_verified") is not True:
        return ToolResult(llm_response={"error": "verification_required"})
    details = dict(context.memory.get("project.recovery_details") or {})
    for key, value in (("appearance", appearance), ("contents", contents), ("delivery_address", delivery_address)):
        if value.strip():
            details[key] = value.strip()
    text = latest_passenger_text(getattr(context, "events", []))
    # Literal mentions are a safety backstop if the model misses medicine/value.
    medicine_text = re.sub(r'\b(?:no|without)\s+(?:insulin|medicine|medication|medicines)\b', '', contents + " " + text, flags=re.I)
    urgent = medicine or bool(re.search(r'\b(insulin|medicine|medication|medicines)\b', medicine_text, re.I))
    amount = max(0, value_rupees, int(details.get("value_rupees", 0)))
    for raw in re.findall(r'(?:rs\.?|inr|₹)\s*([\d,]+)', text, re.I):
        amount = max(amount, int(raw.replace(',', '')))
    details["value_rupees"] = amount
    context.memory.set("project.recovery_details", details)
    context.memory.set("project.recovery_urgent", bool(context.memory.get("project.recovery_urgent")) or urgent)
    context.memory.set("project.recovery_ready", all(details.get(k) for k in ("appearance", "contents", "delivery_address")))
    context.memory.set("project.recovery_handoff_needed", bool(context.memory.get("project.recovery_urgent")) or amount > 100000)
    return ToolResult(llm_response={"urgent": context.memory.get("project.recovery_urgent"), "details_complete": context.memory.get("project.recovery_ready"), "next_step": "Enter block.file for a pending file request. Inside its details step, ask only for missing appearance, contents or delivery address. A person request never skips prerequisites."})
