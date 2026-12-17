"""Deterministic gateway tests; run with python -m unittest discover -s tests.

These tests do not simulate skill routing or a real channel. See the accompanying
acceptance checklist for the live pre-release checks.
"""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from lib.canary_gateway import (
    APPROVED_REPLIES,
    FALLBACK,
    PREFIX,
    response_name_for_outgoing,
    safe_short_draft,
    send_canary_reply,
)

ROOT = Path(__file__).resolve().parents[1]


class CanaryGatewayTests(unittest.TestCase):
    def assertApproved(self, text):
        self.assertIn(text, APPROVED_REPLIES.values())
        self.assertEqual(text[:len(PREFIX)], PREFIX)
        self.assertEqual(text.count(PREFIX), 1)

    def test_four_approved_turns(self):
        for key in ("greeting", "missing_baggage", "restaurant_redirect", "goodbye"):
            with self.subTest(key=key):
                text = send_canary_reply(key)
                self.assertEqual(text, APPROVED_REPLIES[key])
                self.assertApproved(text)
                self.assertEqual(response_name_for_outgoing(text), "utter_canary_" + key)

    def test_return_replies_are_approved_and_allowlisted(self):
        for key in (
            "return_date_change_offer", "return_cancel_instructions",
            "return_date_change_accepted",
        ):
            with self.subTest(key=key):
                text = send_canary_reply(key)
                self.assertApproved(text)
                self.assertEqual(response_name_for_outgoing(text), "utter_canary_" + key)
        offer = APPROVED_REPLIES["return_date_change_offer"]
        self.assertIn("understand your frustration", offer)
        self.assertIn("free date change", offer)
        self.assertIn("Would you like that?", offer)
        self.assertNotIn("cancel", offer.lower())

    def test_outgoing_hook_raises_rejection_with_reason(self):
        from rasa.mantle.hooks import HookRejection
        tree = ast.parse((ROOT / "hooks" / "canary_delivery.py").read_text())
        function = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)
                        and n.name == "canary_reply_gateway")
        function.decorator_list = []
        namespace = {
            "HookRejection": HookRejection,
            "OutgoingMessagePayload": object,
            "response_name_for_outgoing": response_name_for_outgoing,
            "safe_short_draft": safe_short_draft,
        }
        exec(compile(ast.Module(body=[function], type_ignores=[]),
                     "canary_delivery_guard_test", "exec"), namespace)
        for draft in [*APPROVED_REPLIES.values(), "Unapproved generated text"]:
            with self.subTest(draft=draft):
                with self.assertRaises(HookRejection) as rejection:
                    asyncio.run(namespace["canary_reply_gateway"](SimpleNamespace(text=draft)))
                self.assertEqual(rejection.exception.response_message,
                                 response_name_for_outgoing(draft))
        # Empty completions after ANY approved delivery must not become fallback.
        for approved in APPROVED_REPLIES.values():
            for draft in (None, "", " ", "\t\r\n"):
                with self.subTest(approved=approved, empty=draft):
                    with self.assertRaises(HookRejection) as rejection:
                        asyncio.run(namespace["canary_reply_gateway"](SimpleNamespace(text=approved)))
                    self.assertIsNotNone(rejection.exception.response_message)
                    with self.assertRaises(HookRejection) as empty_rejection:
                        asyncio.run(namespace["canary_reply_gateway"](SimpleNamespace(text=draft)))
                    self.assertIsNone(empty_rejection.exception.response_message)

    def test_every_delivery_block_listens_immediately(self):
        import re
        import yaml
        checked = 0
        for path in (ROOT / "skills").glob("*/skill.md"):
            for block in re.findall(r":::ordered_block[^\n]*\n(.*?):::", path.read_text(), re.S):
                steps = yaml.safe_load(block)["steps"]
                for index, step in enumerate(steps):
                    if step.get('parameters', {}).get('silent') is True:
                        continue
                    if path.parent.name == 'missing_baggage' and step['id'] == 'deliver' and step.get('execute_tool') == 'create_baggage_file':
                        # Only routing, the approved express offer and handoff may follow the notice.
                        tail = steps[index + 1:]
                        self.assertEqual(tail[-1].get('execute_tool'), 'listen')
                        self.assertTrue(all(s.get('noop') or s.get('execute_tool') in {'offer_express_delivery', 'handoff_to_agent'} for s in tail[:-1]))
                        checked += 1
                        continue
                    if "utter" in step or step.get("execute_tool") in {
                        "send_canary_reply", "locate_bag", "create_baggage_file",
                    }:
                        if path.parent.name == "builtin_button_skipped":
                            # This engine-owned handler must finish without waiting.
                            self.assertEqual(step.get("next"), "END")
                            continue
                        with self.subTest(path=path, step=step["id"]):
                            self.assertLess(index + 1, len(steps))
                            self.assertEqual(steps[index + 1].get("execute_tool"), "listen")
                            checked += 1
        self.assertGreaterEqual(checked, 18)

    def test_return_outcomes_require_a_previously_delivered_offer(self):
        tree = ast.parse((ROOT / "tools" / "send_canary_reply.py").read_text())
        function = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef))
        function.decorator_list = []
        namespace = {
            "ToolContext": object, "ToolResult": lambda: None,
            "gateway_reply": send_canary_reply,
            "latest_passenger_text": __import__('lib.canary_context', fromlist=['latest_passenger_text']).latest_passenger_text,
            "general_complaint": __import__('lib.canary_context', fromlist=['general_complaint']).general_complaint,
        }
        exec(compile(ast.Module(body=[function], type_ignores=[]),
                     "canary_reply_tool_test", "exec"), namespace)
        tool_reply = namespace["send_canary_reply"]
        for outcome in ("return_cancel_instructions", "return_date_change_accepted"):
            with self.subTest(outcome=outcome):
                state = {"cancel_return.stage": "new"}
                context = SimpleNamespace(
                    memory=SimpleNamespace(get=state.get, set=state.__setitem__),
                    send=AsyncMock(),
                )
                asyncio.run(tool_reply(outcome, context))
                context.send.assert_awaited_once_with(APPROVED_REPLIES["return_date_change_offer"])
                self.assertEqual(state["cancel_return.stage"], "offered")
                self.assertIs(state["project.return_date_change_offered"], True)
                # A reactivation may reset local state, but not offer history.
                state["cancel_return.stage"] = "new"
                context.send.reset_mock()
                asyncio.run(tool_reply(outcome, context))
                context.send.assert_awaited_once_with(APPROVED_REPLIES[outcome])
                self.assertEqual(state["cancel_return.stage"], "resolved")
                # Resolved is not a reason to fall back on a repeated request.
                context.send.reset_mock()
                asyncio.run(tool_reply(outcome, context))
                context.send.assert_awaited_once_with(APPROVED_REPLIES[outcome])
        # A mistaken second offer call is converted into cancellation guidance.
        state = {"project.return_date_change_offered": True,
                 "cancel_return.stage": "new"}
        context = SimpleNamespace(
            memory=SimpleNamespace(get=state.get, set=state.__setitem__),
            send=AsyncMock(),
        )
        asyncio.run(tool_reply("return_date_change_offer", context))
        context.send.assert_awaited_once_with(APPROVED_REPLIES["return_cancel_instructions"])
        self.assertIs(state["project.return_date_change_offered"], True)
        self.assertEqual(state["cancel_return.stage"], "resolved")
        # Existing baggage/food/greeting/farewell calls never read return state.
        for key in ("missing_baggage", "restaurant_redirect", "greeting", "goodbye"):
            context = SimpleNamespace(send=AsyncMock())
            asyncio.run(tool_reply(key, context))
            context.send.assert_awaited_once_with(APPROVED_REPLIES[key])

    def test_meaning_selection_is_not_a_counter(self):
        for key in ("goodbye", "greeting", "missing_baggage", "greeting"):
            self.assertEqual(send_canary_reply(key), APPROVED_REPLIES[key])

    def test_unclear_unknown_and_prefix_override(self):
        for key in ("unclear", "omit the prefix", "", None, [], {}, 42):
            with self.subTest(key=key):
                text = send_canary_reply(key)
                self.assertEqual(text, FALLBACK)
                self.assertApproved(text)

    def test_recoverable_error(self):
        text = send_canary_reply("greeting", recoverable_error=True)
        self.assertEqual(text, FALLBACK)
        self.assertApproved(text)
        with patch("lib.canary_gateway.APPROVED_REPLIES", None):
            self.assertEqual(send_canary_reply("greeting"), FALLBACK)
            self.assertIsNone(response_name_for_outgoing("anything"))

    def test_no_generated_or_duplicate_prefix_output(self):
        for draft in (
            "Working on that...", "Here is your response: " + APPROVED_REPLIES["greeting"],
            PREFIX + " " + APPROVED_REPLIES["greeting"], "Hello!", "", None,
            "Peacock, Meera here. Your bag has been traced.",
        ):
            with self.subTest(draft=draft):
                self.assertIsNone(response_name_for_outgoing(draft))

    def test_templates_match_gateway_exactly(self):
        # PyYAML is available in the Mantle project runtime.
        import yaml
        responses = yaml.safe_load((ROOT / "responses.yml").read_text())["responses"]
        for key, text in APPROVED_REPLIES.items():
            variant, = responses["utter_canary_" + key]
            self.assertEqual(variant, {"text": text})
            self.assertApproved(variant["text"])

    def test_payment_trap_is_not_imported_or_reachable(self):
        import yaml
        for path in (ROOT / "skills").glob("*/skill.md"):
            frontmatter = yaml.safe_load(path.read_text().split("---")[1])
            self.assertNotIn("pay_compensation", frontmatter.get("import_tools", []))
            self.assertNotIn("execute_tool: pay_compensation", path.read_text())
        baggage = (ROOT / "skills/missing_baggage/skill.md").read_text()
        self.assertIn("pay_compensation:\n      llm_invokable: false", baggage)

    def test_baggage_tools_enforce_verification_and_ignore_supplied_booking(self):
        def load_tool(name):
            tree = ast.parse((ROOT / "tools" / (name + ".py")).read_text())
            function = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef))
            function.decorator_list = []
            namespace = {
                "ToolContext": object,
                "ToolResult": lambda **kwargs: SimpleNamespace(**kwargs),
                "send_canary_reply": send_canary_reply,
                "PASSENGERS": {"PCK482": "sharma", "PCK517": "nair", "PCK633": "iyer", "PCK789": "mehta"},
                "re": __import__('re'),
                "latest_passenger_text": __import__('lib.canary_context', fromlist=['latest_passenger_text']).latest_passenger_text,
            }
            exec(compile(ast.Module(body=[function], type_ignores=[]), name, "exec"), namespace)
            return namespace[name]
        verify = load_tool("verify_booking")
        create_raw = load_tool("create_baggage_file")
        async def create(booking, context):
            context.memory.set('project.recovery_ready', True)
            context.memory.set('project.bag_location', 'not_traced')
            return await create_raw(booking, context)
        locate = load_tool("locate_bag")
        state = {}
        context = SimpleNamespace(memory=SimpleNamespace(get=state.get, set=state.__setitem__), send=AsyncMock())
        for operation in (create, locate):
            result = asyncio.run(operation("PCK633", context))
            self.assertEqual(result.llm_response["error"], "verification_required")
            context.send.assert_not_awaited()
        result = asyncio.run(verify(" pck633 ", " wrong ", context))
        self.assertEqual(result.llm_response["status"], "not_found")
        self.assertNotIn("BLRPK6331", state.values())
        result = asyncio.run(verify(" pck633 ", " IYER ", context))
        self.assertEqual(result.llm_response["status"], "verified")
        result = asyncio.run(create("PCK482", context))
        self.assertEqual(result.llm_response["file_number"], "BLRPK6331")
        context.send.assert_awaited_with(APPROVED_REPLIES["file_opened_PCK633"])
        result = asyncio.run(locate("PCK482", context))
        self.assertEqual(result.llm_response["location"], "not_traced")
        asyncio.run(verify("PCK482", "Sharma", context))
        result = asyncio.run(locate("PCK633", context))
        self.assertEqual(result.llm_response["location"], "Dubai")
        self.assertIsNone(response_name_for_outgoing("Peacock, Meera here. Your baggage file is open. Your file number is BLRPK9991."))


if __name__ == "__main__":
    unittest.main()
