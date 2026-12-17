"""Read the latest passenger text without retaining process-global state."""
import re

def latest_passenger_text(events):
    for event in reversed(events):
        data = event if isinstance(event, dict) else None
        if data is None:
            for method in ("as_dict", "model_dump"):
                serializer = getattr(event, method, None)
                if callable(serializer):
                    data = serializer()
                    break
        data = data if isinstance(data, dict) else {}
        kind = str(data.get("event", data.get("type", type(event).__name__))).lower()
        if 'user' in kind:
            nested = data.get('data', {})
            nested = nested if isinstance(nested, dict) else {}
            return str(data.get("text", nested.get('text', getattr(event, "text", ""))) or "")
    return ""

def general_complaint(text):
    """General service abuse is not an implicit flight choice or offer refusal."""
    if re.search(r'cancel|return flight|date[ -]?change|offer|alternative', text, re.I):
        return False
    return bool(re.search(r'\bdumb\b|\bstupid\b|\bidiot\b|\bslow\b|slowness|\bempathy\b|your service|useless|not helpful|not helping|rude|frustrat|can.t deal|sorry for', text, re.I))
