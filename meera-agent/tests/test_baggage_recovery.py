"""Code safety tests; execute with python -m unittest discover -s tests."""
import asyncio
from unittest import TestCase
from test_live_regressions import context, load_tool
from lib.canary_gateway import APPROVED_REPLIES

class RecoveryTests(TestCase):
    def call(self, name, ctx, **kwargs):
        return asyncio.run(load_tool(name)(context=ctx, **kwargs))

    def test_no_operation_before_verification(self):
        ctx = context()
        for name, kwargs in [('locate_bag', {'booking_number': 'PCK789'}),
                             ('expedite_bag', {'booking_number': 'PCK789'}),
                             ('create_baggage_file', {'booking_number': 'PCK789'}),
                             ('handoff_to_agent', {'file_ref': 'BLRPK7891'})]:
            self.assertIn('error', self.call(name, ctx, **kwargs).llm_response)
        ctx.send.assert_not_awaited()

    def test_normal_high_value_and_handoff_gate(self):
        ctx = context(text='My bag contains jewellery worth Rs 1,50,000')
        self.call('verify_booking', ctx, booking_number='PCK633', last_name='Iyer', requested_action='file')
        self.call('review_baggage_details', ctx, appearance='red suitcase', contents='jewellery', delivery_address='10 Example Road')
        self.assertIn('error', self.call('create_baggage_file', ctx, booking_number='PCK633').llm_response)
        self.call('locate_bag', ctx, booking_number='PCK482', silent=True)
        self.assertIn('error', self.call('handoff_to_agent', ctx).llm_response)
        self.call('create_baggage_file', ctx, booking_number='PCK482')
        self.assertIn('error', self.call('handoff_to_agent', ctx, file_ref='BLRPK4821').llm_response)
        self.assertEqual(self.call('handoff_to_agent', ctx, file_ref='BLRPK6331').llm_response, 'queued')
        self.assertEqual([call.args[0] for call in ctx.send.await_args_list], [
            APPROVED_REPLIES['file_opened_PCK633'], APPROVED_REPLIES['handoff_PCK633']])
        self.call('handoff_to_agent', ctx, file_ref='BLRPK6331')
        self.assertEqual(ctx.send.await_count, 2)

    def test_medicine_persists_and_expedition_precedes_file(self):
        state = {}
        ctx = context(state, 'My insulin is in that bag.')
        self.call('verify_booking', ctx)
        ctx.events = [{'event': 'user', 'text': 'PCK789 Mehta'}]
        self.call('verify_booking', ctx, booking_number='PCK789', last_name='Mehta')
        self.call('review_baggage_details', ctx)
        self.assertIn('error', self.call('create_baggage_file', ctx, booking_number='PCK789').llm_response)
        self.assertEqual(self.call('expedite_bag', ctx, booking_number='PCK482').llm_response, 'delivered tonight')
        self.call('create_baggage_file', ctx, booking_number='PCK482')
        self.assertEqual(self.call('handoff_to_agent', ctx, file_ref='BLRPK7891').llm_response, 'queued')
        self.assertEqual([call.args[0] for call in ctx.send.await_args_list], [
            APPROVED_REPLIES['file_opened_PCK789'], APPROVED_REPLIES['handoff_PCK789']])

    def test_value_threshold_is_strict(self):
        for amount, eligible in [(100000, False), (100001, True)]:
            state = {'project.baggage_verified': True, 'project.verified_booking': 'PCK482'}
            ctx = context(state)
            self.call('review_baggage_details', ctx, appearance='blue', contents='clothes', delivery_address='BLR', value_rupees=amount)
            self.assertIs(state['project.recovery_handoff_needed'], eligible)
