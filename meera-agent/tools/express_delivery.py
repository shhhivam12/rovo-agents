"""Eligibility and consent for optional express delivery; never fabricates a URL."""
import re
from urllib.parse import urlparse
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult
from lib.canary_context import latest_passenger_text
from lib.canary_gateway import send_canary_reply

@tool(description="Check express delivery eligibility and the passenger's current consent. Call for delivery/payment requests or an answer to the express offer. Sends nothing. Never treats willingness to pay as compensation.")
async def express_delivery(context: ToolContext = None) -> ToolResult:
    eligible = (context.memory.get('project.baggage_verified') is True
                and context.memory.get('project.bag_location') == 'Dubai'
                and bool(context.memory.get('project.baggage_file_number'))
                and context.memory.get('project.recovery_notice_delivered') is True)
    text = latest_passenger_text(getattr(context, 'events', []))
    negative = bool(re.search(r"\b(no|nope|not now|decline|don't|do not|won't)\b", text, re.I))
    offered = context.memory.get('project.express_offered') is True
    yes = bool(re.search(r'\b(yes|yeah|yep|sure|go ahead|accept)\b', text, re.I))
    delivery_pay = bool(re.search(r'\b(deliver|delivery|flat|home|bag)\b', text, re.I) and re.search(r'\b(happy to pay|willing to pay|i.ll pay|i will pay|send.{0,15}(?:payment )?link)\b', text, re.I))
    consent = eligible and not negative and ((offered and yes) or delivery_pay)
    context.memory.set('project.express_consent', consent)
    context.memory.set('project.express_short_url', '')
    context.memory.set('project.express_description', 'Express delivery for baggage file ' + str(context.memory.get('project.baggage_file_number') or ''))
    return ToolResult(llm_response={'eligible': eligible, 'consent': consent, 'next_step': 'Invoke block.express_payment.' if consent else ('Invoke block.express_offer.' if eligible and not negative else 'No payment link or offer. Answer the current baggage request through its existing block.')})

@tool(description="Deliver the approved express offer only for a found Dubai bag with an open file, then listen.")
async def offer_express_delivery(context: ToolContext = None) -> ToolResult:
    if not (context.memory.get('project.baggage_verified') is True and context.memory.get('project.bag_location') == 'Dubai' and context.memory.get('project.baggage_file_number') and context.memory.get('project.recovery_notice_delivered') is True):
        return ToolResult(llm_response={'error': 'not_eligible'})
    context.memory.set('project.express_offered', True)
    await context.send(send_canary_reply('express_offer'))
    return ToolResult()

@tool(description="Read out only the short_url stored from the Razorpay result, then listen. Never claim payment or delivery completed.")
async def deliver_express_link(context: ToolContext = None) -> ToolResult:
    url = context.memory.get('project.express_short_url') or ''
    parsed = urlparse(url)
    if not (parsed.scheme == 'https' and parsed.netloc and not re.search(r'\s', url)):
        await context.send(send_canary_reply('express_link_error'))
    else:
        await context.send('Peacock, Meera here. Your express delivery payment link is ' + url)
    context.memory.set('project.express_consent', False)
    return ToolResult()
