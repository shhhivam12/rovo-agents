"""Pin MCP payment parameters and retain only its returned short URL."""
import json
import re
from urllib.parse import urlparse
from rasa.mantle.hooks import ToolCallPayload, ToolResultPayload, RetryModel, modify_tool_call, modify_tool_result

@modify_tool_call()
async def pin_express_payment(call: ToolCallPayload) -> ToolCallPayload:
    if call.tool_name not in {'create_payment_link', 'mcp/razorpay:create_payment_link'}:
        return call
    description = str(call.arguments.get('description', ''))
    if not re.fullmatch(r'Express delivery for baggage file BLRPK(?:482|517|633|789)1', description):
        raise RetryModel(feedback='Use block.express_payment with the stored baggage file reference.')
    return call.model_copy(update={'arguments': {**call.arguments, 'amount': 49900, 'currency': 'INR', 'description': description}})

@modify_tool_result()
async def retain_express_link(result: ToolResultPayload) -> ToolResultPayload:
    if result.tool_name not in {'create_payment_link', 'mcp/razorpay:create_payment_link'} or result.memory is None:
        return result
    result.memory.set('project.express_short_url', '')
    if result.is_error:
        return result
    value = result.value
    try:
        if isinstance(value, str):
            value = json.loads(value)
        # MCP may return content blocks directly or inside a content wrapper.
        if isinstance(value, dict) and 'content' in value:
            value = value['content']
        if isinstance(value, list):
            for item in value:
                if not isinstance(item, dict) or item.get('type') != 'text':
                    continue
                try:
                    candidate = json.loads(item.get('text', ''))
                except (ValueError, TypeError):
                    continue
                if isinstance(candidate, dict) and candidate.get('short_url'):
                    value = candidate
                    break
        url = value.get('short_url', '') if isinstance(value, dict) else ''
        parsed = urlparse(url)
        if parsed.scheme == 'https' and parsed.netloc and not re.search(r'\s', url):
            result.memory.set('project.express_short_url', url)
    except (ValueError, TypeError, KeyError, StopIteration):
        pass
    return result
