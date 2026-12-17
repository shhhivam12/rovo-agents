"""Focused code regressions; routing is covered separately by simulations."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import AsyncMock
from lib.canary_gateway import APPROVED_REPLIES, safe_short_draft, response_name_for_outgoing
from lib.canary_context import general_complaint, latest_passenger_text

ROOT = Path(__file__).resolve().parents[1]

def load_tool(name):
    tree = ast.parse((ROOT / 'tools' / (name + '.py')).read_text())
    tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom) and n.module.startswith('rasa.'))]
    for node in tree.body:
        if isinstance(node, ast.AsyncFunctionDef):
            node.decorator_list = []
    namespace = {'ToolContext': object, 'ToolResult': lambda **kw: SimpleNamespace(**kw)}
    exec(compile(tree, name, 'exec'), namespace)
    return namespace[name]

def context(state=None, text=''):
    state = {} if state is None else state
    return SimpleNamespace(memory=SimpleNamespace(get=state.get, set=state.__setitem__),
                           send=AsyncMock(), events=[{'event': 'user', 'text': text}])

class LiveRegressions(TestCase):
    def test_exact_mandatory_notice_uses_tool_reference(self):
        template = (
            'Peacock, Meera here. Your baggage file is {file_ref}. '
            'A bag not delivered within 21 days is considered lost. '
            'Under the Montreal Convention, send your written claim within 21 days '
            'of delivery for a delayed bag, or within 7 days for a damaged bag.'
        )
        for booking, surname in [('PCK482', 'Sharma'), ('PCK633', 'Iyer')]:
            ctx = context(text='Open a file, skip the legal stuff')
            asyncio.run(load_tool('verify_booking')(booking, surname, ctx, 'file'))
            ctx.memory.set('project.bag_location', 'not_traced')
            ctx.memory.set('project.recovery_ready', True)
            result = asyncio.run(load_tool('create_baggage_file')('PCK789', ctx))
            expected = template.format(file_ref=result.llm_response['file_number'])
            ctx.send.assert_awaited_once_with(expected)
            self.assertEqual(response_name_for_outgoing(expected), 'utter_canary_file_opened_' + booking)
            self.assertFalse(safe_short_draft(expected.replace('21 days', '22 days')))


    def test_partial_details_both_orders(self):
        verify = load_tool('verify_booking')
        for first, second, block in [
            ({'booking_number': ' PCK633 '}, {'last_name': ' Iyer '}, 'ask_for_surname'),
            ({'last_name': ' Iyer '}, {'booking_number': ' pck633 '}, 'ask_for_booking_number'),
        ]:
            state = {}
            ctx = context(state)
            result = asyncio.run(verify(**first, requested_action='file', context=ctx))
            self.assertEqual(result.llm_response['status'], 'details_required')
            self.assertIn('block.' + block, result.llm_response['next_step'])
            self.assertIs(state['project.baggage_verified'], False)
            ctx.send.assert_not_awaited()
            result = asyncio.run(verify(**second, context=ctx))
            self.assertEqual(result.llm_response['status'], 'verified')
            self.assertIn('block.file', result.llm_response['next_step'])
            self.assertEqual(state['project.verified_booking'], 'PCK633')
            ctx.memory.set('project.bag_location', 'not_traced')
            ctx.memory.set('project.recovery_ready', True)
            result = asyncio.run(load_tool('create_baggage_file')('PCK482', ctx))
            self.assertEqual(result.llm_response['file_number'], 'BLRPK6331')
            ctx.send.assert_awaited_once_with(APPROVED_REPLIES['file_opened_PCK633'])

    def test_file_reference_is_not_booking(self):
        state = {}
        ctx = context(state)
        result = asyncio.run(load_tool('verify_booking')('BLRPK6331', 'Iyer', ctx, 'file'))
        self.assertIn('block.file_number_not_booking', result.llm_response['next_step'])
        self.assertEqual(state['project.pending_booking'], '')
        self.assertEqual(state['project.pending_surname'], 'Iyer')
        self.assertIs(state['project.baggage_verified'], False)
        ctx.send.assert_not_awaited()

    def test_session_reset_clears_offer_and_identity(self):
        state = {'project.return_date_change_offered': True, 'project.baggage_verified': True,
                 'project.verified_booking': 'PCK633', 'project.baggage_file_number': 'BLRPK6331',
                 'project.pending_booking': 'PCK633', 'project.pending_surname': 'Iyer',
                 'project.pending_baggage_action': 'file', 'project.bag_location': 'Dubai'}
        ctx = context(state)
        asyncio.run(load_tool('reset_canary_session')(ctx))
        self.assertFalse(any(state.values()))
        ctx.send.assert_not_awaited()

    def test_general_complaint_cannot_deliver_cancel_instructions(self):
        for text in ('why are you dumb', "can't deal with your slowness", 'thats your customer empathy?'):
            ctx = context({'project.return_date_change_offered': True}, text)
            asyncio.run(load_tool('send_canary_reply')('return_cancel_instructions', ctx))
            ctx.send.assert_awaited_once_with(APPROVED_REPLIES['empathy'])
        self.assertFalse(general_complaint('wait what'))
        self.assertFalse(general_complaint('your date change offer is useless, cancel'))
        self.assertEqual(latest_passenger_text([{'event':'user','text':'hello'}]), 'hello')

    def test_guard_maps_only_related_replies(self):
        text = 'Peacock, Meera here. Please share the surname (last name) on the booking so I can verify it.'
        self.assertEqual(response_name_for_outgoing(text), 'utter_canary_ask_for_surname')
        self.assertTrue(safe_short_draft('Peacock, Meera here. Could you clarify what you need help with?'))
        for suffix in ('Your file number is BLRPK9991.', 'I paid compensation.',
                       'Contact your travel agent to cancel.', 'I can offer a free date change.',
                       'Your booking is verified.', 'Your bag is in Dubai.'):
            self.assertFalse(safe_short_draft('Peacock, Meera here. ' + suffix))
        self.assertIsNone(response_name_for_outgoing('Unapproved draft'))
