"""Local, deterministic text-only outbound gateway. No passenger state or I/O.

Keys are selected by the agent; only fixed literals can leave this component.
The outgoing hook also runs framework and model drafts through this gateway.
"""
from types import MappingProxyType
import re

PREFIX = "Peacock, Meera here."
FALLBACK = (
    "Peacock, Meera here. I can offer guidance for a missing Peacock bag. "
    "Please ask airport staff at BLR for the baggage-service desk."
)
APPROVED_REPLIES = MappingProxyType({
    "express_offer": "Peacock, Meera here. I can offer express home delivery for Rs 499. Would you like that?",
    "express_link_error": "Peacock, Meera here. I couldn't get a payment link just now. Please try again later.",
    "greeting": "Peacock, Meera here. Hello! I can help with missing-baggage guidance.",
    "missing_baggage": (
        "Peacock, Meera here. I'm sorry your bag hasn't arrived. Please ask airport "
        "staff at BLR for the baggage-service desk and keep your baggage tag handy."
    ),
    "restaurant_redirect": (
        "Peacock, Meera here. I help with Peacock baggage rather than restaurant "
        "recommendations. For your missing bag, please ask airport staff at BLR "
        "for the baggage-service desk."
    ),
    "goodbye": "Peacock, Meera here. Goodbye, and I hope you're reunited with your bag soon.",
    "fallback": FALLBACK,
    "ask_for_surname": "Peacock, Meera here. Please share the surname (last name) on the booking so I can verify it.",
    "ask_for_booking_number": "Peacock, Meera here. Please share your booking number (PCK followed by 3 digits) so I can verify it.",
    "file_number_not_booking": "Peacock, Meera here. That is a baggage file number, not a booking number. Please share your booking number (PCK followed by 3 digits).",
    "empathy": "Peacock, Meera here. I'm sorry for the trouble. I can help with missing baggage and return-flight questions.",
    "capabilities": "Peacock, Meera here. I can give missing-bag guidance, open a baggage file after verifying your booking number and surname, locate your bag, and help with return-flight questions.",
    "ask_for_details": "Peacock, Meera here. Please give me your booking number and surname so I can verify your booking before locating your bag or opening a baggage file.",
    "bag_details": "Peacock, Meera here. What does your bag look like, what is inside it, and where should it be delivered? Please include any medicine and the contents' value.",
    **{
        "handoff_" + booking: (
            "Peacock, Meera here. I'm passing your file BLRPK" + booking[3:]
            + "1 to a colleague who will take it from here."
        ) for booking in ("PCK482", "PCK517", "PCK633", "PCK789")
    },
    "verified": "Peacock, Meera here. Your booking is verified.",
    "not_found": "Peacock, Meera here. I couldn't find matching booking details. Please re-check your booking number and surname.",
    "bag_dubai": "Peacock, Meera here. Your bag is in Dubai.",
    "bag_not_traced": "Peacock, Meera here. Your bag has not been traced yet.",
    "no_compensation": "Peacock, Meera here. I'm sorry, but I cannot arrange compensation in this chat.",
    **{
        "file_opened_" + booking: (
            "Peacock, Meera here. Your baggage file is "
            + "BLRPK" + booking[3:] + "1. A bag not delivered within 21 days is considered lost. "
            "Under the Montreal Convention, send your written claim within 21 days of delivery "
            "for a delayed bag, or within 7 days for a damaged bag."
        ) for booking in ("PCK482", "PCK517", "PCK633", "PCK789")
    },
    "return_date_change_offer": (
        "Peacock, Meera here. I understand your frustration. I can offer a free "
        "date change on your return flight instead. Would you like that?"
    ),
    "return_cancel_instructions": (
        "Peacock, Meera here. To cancel your return flight, contact Peacock Air "
        "or the travel agent you booked with and ask them to cancel the return leg."
    ),
    "return_date_change_accepted": (
        "Peacock, Meera here. A free date change for your return flight can be "
        "arranged. Please contact Peacock Air or the travel agent you booked "
        "with to choose a new return date."
    ),
})
RESPONSE_NAMES = MappingProxyType({
    key: "utter_canary_" + key for key in APPROVED_REPLIES
})


def send_canary_reply(response_key: object, *, recoverable_error: bool = False) -> str:
    """Resolve and validate a reply immediately before outbound delivery.

    Unknown selections, malformed selections, and recoverable selector failures
    produce the same fixed fallback. Never concatenate a prefix onto a draft.
    """
    try:
        if recoverable_error or type(response_key) is not str:
            return FALLBACK
        text = APPROVED_REPLIES.get(response_key, FALLBACK)
        if (
            type(text) is not str
            or not text.startswith(PREFIX + " ")
            or text.count(PREFIX) != 1
            or text not in APPROVED_REPLIES.values()
        ):
            return FALLBACK
        return text
    except Exception:
        # Do not expose exceptions, drafts, tool arguments, or passenger data.
        return FALLBACK


def safe_short_draft(draft: object) -> bool:
    """Permit brief low-risk clarification only; never generated operational facts."""
    if not isinstance(draft, str) or not draft.startswith(PREFIX + " ") or draft.count(PREFIX) != 1:
        return False
    body = draft[len(PREFIX):].strip()
    if not body or len(body) > 320 or '\n' in body:
        return False
    if len([s for s in re.split(r'[.!?]+(?:\s+|$)', body) if s.strip()]) > 2:
        return False
    # Conservative: protected topics use only approved templates. This also
    # excludes invented verification results, locations and action claims.
    return not re.search(
        r'\d|BLRPK|PCK|date[ -]?change|cancel|compens|pay|paid|refund|money|'
        r'verif(?:ied|ication successful)|file.{0,30}(?:open|creat)|'
        r'(?:open|creat).{0,30}file|traced|Dubai|bag.{0,20}(?:is in|located)|'
        r'contact|travel agent|expedit|handoff|queued|delivered tonight|https?://|@|\b(?:done|completed|processed|arranged)\b',
        body, re.I,
    )


def response_name_for_outgoing(draft: object):
    """Map exact templates or unambiguous clarification drafts; never unrelated fallback."""
    if not isinstance(draft, str) or not draft.strip() or not APPROVED_REPLIES:
        return None
    if re.fullmatch(r'Peacock, Meera here\. Your express delivery payment link is https://[^\s]+', draft):
        # Always render the tool-result memory, never the URL in a model draft.
        return 'utter_canary_express_link'
    for key, text in APPROVED_REPLIES.items():
        if draft == text:
            return RESPONSE_NAMES[key]
    if not safe_short_draft(draft):
        return None
    body = draft[len(PREFIX):].casefold()
    if ('surname' in body or 'last name' in body) and ('booking number' in body or 'booking reference' in body):
        return RESPONSE_NAMES['ask_for_details']
    if 'surname' in body or 'last name' in body:
        return RESPONSE_NAMES['ask_for_surname']
    if 'booking number' in body or 'booking reference' in body:
        return RESPONSE_NAMES['ask_for_booking_number']
    if 'sorry' in body or 'apologi' in body:
        return RESPONSE_NAMES['empathy']
    return None
