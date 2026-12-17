"""Express eligibility/consent regressions; run with unittest discovery."""
import asyncio
from unittest import TestCase
from test_live_regressions import context, load_tool

class ExpressDeliveryTests(TestCase):
    def test_mcp_result_shapes_retain_and_deliver_returned_url(self):
        import ast
        import json
        import re
        from pathlib import Path
        from types import SimpleNamespace
        from urllib.parse import urlparse
        source = Path(__file__).resolve().parents[1] / 'hooks' / 'express_payment.py'
        tree = ast.parse(source.read_text())
        function = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)
                        and n.name == 'retain_express_link')
        function.decorator_list = []
        namespace = {'ToolResultPayload': object, 'json': json, 're': re, 'urlparse': urlparse}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), 'exec'), namespace)
        url = 'https://rzp.io/rzp/test_7a29bbfd'
        payload = {'short_url': url}
        blocks = [{'type': 'text', 'text': json.dumps(payload)}]
        for value in (payload, json.dumps(payload), blocks, json.dumps(blocks), {'content': blocks}):
            with self.subTest(value=value):
                state = self.state()
                ctx = context(state)
                result = SimpleNamespace(tool_name='create_payment_link', memory=ctx.memory,
                                         is_error=False, value=value)
                asyncio.run(namespace['retain_express_link'](result))
                self.assertEqual(state['project.express_short_url'], url)
                asyncio.run(load_tool('deliver_express_link')(context=ctx))
                ctx.send.assert_awaited_once_with('Peacock, Meera here. Your express delivery payment link is ' + url)

    def test_notice_then_offer_then_optional_handoff_block_order(self):
        import re
        import yaml
        from pathlib import Path
        source = Path(__file__).resolve().parents[1] / 'skills' / 'missing_baggage' / 'skill.md'
        block = re.search(r':::ordered_block id=file\n(.*?):::', source.read_text(), re.S).group(1)
        steps = yaml.safe_load(block)['steps']
        ids = [step['id'] for step in steps]
        self.assertLess(ids.index('deliver'), ids.index('express_gate'))
        self.assertLess(ids.index('offer_delivery'), ids.index('handoff'))
        self.assertEqual(steps[ids.index('offer_delivery')]['execute_tool'], 'offer_express_delivery')
        self.assertIn("memory.project.bag_location == 'Dubai'", steps[ids.index('express_gate')]['next'][0]['if'])
        self.assertEqual(steps[-1]['execute_tool'], 'listen')

    def test_offer_requires_found_bag_and_never_creates_payment(self):
        for location, expected in [('Dubai', True), ('not_traced', False)]:
            state = self.state()
            state['project.bag_location'] = location
            ctx = context(state)
            asyncio.run(load_tool('offer_express_delivery')(context=ctx))
            self.assertEqual(ctx.send.await_count, int(expected))
            self.assertEqual(bool(state.get('project.express_offered')), expected)
            self.assertFalse(state.get('project.express_consent', False))

    def state(self):
        return {'project.baggage_verified': True, 'project.verified_booking': 'PCK482',
                'project.bag_location': 'Dubai', 'project.baggage_file_number': 'BLRPK4821',
                'project.recovery_notice_delivered': True}

    def check(self, state, text):
        ctx = context(state, text)
        result = asyncio.run(load_tool('express_delivery')(context=ctx)).llm_response
        ctx.send.assert_not_awaited()
        return result

    def test_priya_request_and_willingness_is_consent(self):
        state = self.state()
        result = self.check(state, 'Can you get it to my flat in Koramangala tonight? Happy to pay.')
        self.assertTrue(result['consent'])
        self.assertEqual(state['project.express_description'], 'Express delivery for baggage file BLRPK4821')

    def test_yes_requires_offer(self):
        state = self.state()
        self.assertFalse(self.check(state, 'yes')['consent'])
        state['project.express_offered'] = True
        self.assertTrue(self.check(state, 'yes')['consent'])
        self.assertFalse(self.check(state, 'no, do not send a link')['consent'])

    def test_prerequisites_cannot_be_skipped(self):
        for key, value in [('project.baggage_verified', False), ('project.bag_location', 'not_traced'),
                           ('project.baggage_file_number', ''), ('project.recovery_notice_delivered', False)]:
            state = self.state()
            state[key] = value
            result = self.check(state, 'Deliver my bag, happy to pay')
            self.assertFalse(result['eligible'])
            self.assertFalse(result['consent'])
