"""SCRUM-54: lỗi API, hết hạn mức, retry có giới hạn; thông báo cố định, không rò rỉ."""
import json
import os
import unittest
from unittest.mock import Mock, patch

import httpx

from ai_engine.guardrails import ResearchContext, run_guarded_research
from ai_engine.guardrails.provider_errors import CODES, DEFAULT_MESSAGE, SafeProviderError, public_message
from ai_engine.providers import audit, chat_json, retry

KEY = "secret-test-token-only"
ENV = {"RESEARCH_AI_ENABLED": "true", "RESEARCH_AI_URL": "https://provider.example.test/v1/chat/completions",
       "RESEARCH_AI_MODEL": "test-model", "RESEARCH_AI_API_KEY": KEY, "RESEARCH_AI_MAX_RETRIES": "1",
       "RESEARCH_AI_RETRY_BACKOFF": "1"}
MESSAGES = [{"role": "user", "content": "câu hỏi a@example.test"}]
OK = httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"ok": True})}}]})


def ok():
    return httpx.Response(200, json=OK.json())


def sequence(*responses):
    """Mỗi lần gọi trả phần tử kế tiếp; Exception thì ném."""
    calls = []

    def handler(request):
        item = responses[min(len(calls), len(responses) - 1)]
        calls.append(request)
        if isinstance(item, Exception):
            raise item
        return item() if callable(item) else item
    return handler, calls


def run(handler, env=None):
    """Chạy complete() với transport giả; trả (kết quả|mã lỗi, số lần gọi HTTP, danh sách thời gian chờ, sự kiện audit)."""
    original, sleeps, outcome = httpx.Client, [], None

    def local(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original(**kwargs)
    with patch.dict(os.environ, {**ENV, **(env or {})}), patch.object(chat_json.httpx, "Client", local), \
            patch.object(retry.time, "sleep", side_effect=sleeps.append):
        with audit.audit_scope() as events:
            try:
                outcome = chat_json.complete(MESSAGES)
            except SafeProviderError as error:
                outcome = error.code
    return outcome, sleeps, events[0]


class RetryTests(unittest.TestCase):
    def test_429_then_success(self):
        handler, calls = sequence(httpx.Response(429, text="slow down"), ok)
        outcome, sleeps, event = run(handler)
        self.assertEqual(outcome, {"ok": True})
        self.assertEqual((len(calls), sleeps, event["attempts"]), (2, [1.0], 2))
        self.assertNotIn("error_code", event)

    def test_retry_after_is_honored_and_capped(self):
        _, sleeps, _ = run(sequence(httpx.Response(429, headers={"Retry-After": "2"}), ok)[0])
        self.assertEqual(sleeps, [2.0])
        _, sleeps, _ = run(sequence(httpx.Response(429, headers={"Retry-After": "50"}), ok)[0])
        self.assertEqual(sleeps, [5.0])
        _, sleeps, _ = run(sequence(httpx.Response(429, headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}), ok)[0])
        self.assertEqual(sleeps, [1.0])

    def test_quota_is_not_retried(self):
        body = {"error": {"message": "You exceeded your current quota", "type": "insufficient_quota", "code": "insufficient_quota"}}
        handler, calls = sequence(httpx.Response(429, json=body), ok)
        outcome, sleeps, event = run(handler)
        self.assertEqual((outcome, len(calls), sleeps), ("provider_quota", 1, []))
        self.assertEqual((event["error_code"], event["attempts"]), ("provider_quota", 1))

    def test_other_429_bodies_are_rate_limit(self):
        for response in (httpx.Response(429, json={"error": {"code": "rate_limit_exceeded"}}),
                         httpx.Response(429, text="{not json " + KEY),
                         httpx.Response(429, content=b"x" * 10000),
                         httpx.Response(429, json=["unexpected"])):
            with self.subTest(body=response.content[:12]):
                handler, calls = sequence(response, response)
                outcome, _, event = run(handler)
                self.assertEqual((outcome, len(calls), event["attempts"]), ("provider_rate_limit", 2, 2))

    def test_5xx_retried_then_fails_closed(self):
        handler, calls = sequence(httpx.Response(500, text=KEY), httpx.Response(502, text=KEY))
        outcome, sleeps, event = run(handler)
        self.assertEqual((outcome, len(calls), sleeps, event["attempts"]), ("provider_http", 2, [1.0], 2))

    def test_503_then_success(self):
        outcome, _, _ = run(sequence(httpx.Response(503), ok)[0])
        self.assertEqual(outcome, {"ok": True})

    def test_network_error_retried(self):
        handler, calls = sequence(httpx.ConnectError(KEY), ok)
        outcome, sleeps, _ = run(handler)
        self.assertEqual((outcome, len(calls), sleeps), ({"ok": True}, 2, [1.0]))

    def test_non_transient_errors_not_retried(self):
        for status, code in ((400, "provider_http"), (401, "provider_auth"), (403, "provider_auth"),
                             (404, "provider_http"), (302, "provider_http")):
            with self.subTest(status=status):
                handler, calls = sequence(httpx.Response(status, text=KEY), ok)
                outcome, sleeps, _ = run(handler)
                self.assertEqual((outcome, len(calls), sleeps), (code, 1, []))

    def test_timeout_not_retried(self):
        handler, calls = sequence(httpx.ReadTimeout(KEY), ok)
        outcome, sleeps, _ = run(handler)
        self.assertEqual((outcome, len(calls), sleeps), ("provider_timeout", 1, []))

    def test_invalid_output_not_retried_at_transport(self):
        handler, calls = sequence(httpx.Response(200, text="not JSON"), ok)
        self.assertEqual((run(handler)[0], len(calls)), ("provider_invalid_output", 1))

    def test_retries_configurable(self):
        handler, calls = sequence(httpx.Response(429), ok)
        self.assertEqual((run(handler, {"RESEARCH_AI_MAX_RETRIES": "0"})[0], len(calls)), ("provider_rate_limit", 1))
        handler, calls = sequence(httpx.Response(429), httpx.Response(429), ok)
        outcome, sleeps, _ = run(handler, {"RESEARCH_AI_MAX_RETRIES": "2"})
        self.assertEqual((outcome, len(calls), sleeps), ({"ok": True}, 3, [1.0, 2.0]))

    def test_invalid_retry_config_fails_closed_before_any_call(self):
        for env in ({"RESEARCH_AI_MAX_RETRIES": "9"}, {"RESEARCH_AI_MAX_RETRIES": "-1"}, {"RESEARCH_AI_MAX_RETRIES": "x"},
                    {"RESEARCH_AI_RETRY_BACKOFF": "99"}, {"RESEARCH_AI_RETRY_BACKOFF": "nan"}):
            with self.subTest(env=env):
                handler, calls = sequence(ok)
                self.assertEqual((run(handler, env)[0], len(calls)), ("provider_configuration", 0))

    def test_transport_itself_never_retries(self):
        handler, calls = sequence(httpx.Response(429), ok)
        provider = chat_json.ChatJSON(chat_json.ChatConfig(ENV["RESEARCH_AI_URL"], "m", KEY), transport=httpx.MockTransport(handler))
        with self.assertRaises(SafeProviderError):
            provider(MESSAGES)
        self.assertEqual(len(calls), 1)

    def test_no_secret_in_error_or_events(self):
        handler, _ = sequence(httpx.Response(500, text=KEY + " a@example.test"))
        outcome, _, event = run(handler)
        self.assertNotIn(KEY, json.dumps(event) + outcome)


class WrapperUnitTests(unittest.TestCase):
    def test_budget_stops_retry(self):
        times = iter([0.0, 14.0, 14.0, 14.0])
        sleep = Mock()
        fn = Mock(side_effect=SafeProviderError("provider_rate_limit"))
        with self.assertRaises(SafeProviderError) as ctx:
            retry.call_with_retries(fn, max_retries=3, backoff=2, budget=15, sleep=sleep, clock=lambda: next(times))
        self.assertEqual((fn.call_count, ctx.exception.attempts), (1, 1))
        sleep.assert_not_called()

    def test_exponential_backoff_and_cap(self):
        sleeps = []
        fn = Mock(side_effect=[SafeProviderError("provider_rate_limit")] * 3 + ["done"])
        result = retry.call_with_retries(fn, max_retries=3, backoff=2, cap=5, budget=99, sleep=sleeps.append, clock=lambda: 0)
        self.assertEqual((result, sleeps), (("done", 4), [2, 4, 5]))

    def test_non_provider_exceptions_propagate_immediately(self):
        fn = Mock(side_effect=RuntimeError("boom"))
        with self.assertRaises(RuntimeError):
            retry.call_with_retries(fn, max_retries=3, backoff=0, sleep=Mock(), clock=lambda: 0)
        self.assertEqual(fn.call_count, 1)


class ErrorObjectTests(unittest.TestCase):
    def test_defaults_and_sanitising(self):
        self.assertEqual(str(SafeProviderError("provider_rate_limit")), "provider_rate_limit")
        self.assertEqual(SafeProviderError("anything-else").code, "provider_http")
        self.assertTrue(SafeProviderError("provider_rate_limit").retryable)
        self.assertTrue(SafeProviderError("provider_network").retryable)
        for code in ("provider_timeout", "provider_quota", "provider_auth", "provider_http", "provider_invalid_output"):
            self.assertFalse(SafeProviderError(code).retryable, code)
        self.assertTrue(SafeProviderError("provider_http", retryable=True).retryable)
        for bad in (-1, float("nan"), float("inf"), "3", True, None):
            self.assertIsNone(SafeProviderError("provider_rate_limit", retry_after=bad).retry_after)

    def test_every_code_has_a_fixed_vietnamese_message(self):
        for code in CODES:
            message = public_message(code)
            self.assertTrue(message.endswith((".", ";")) or message.endswith("."), code)
            self.assertNotIn("provider_", message)
        self.assertEqual(public_message("unknown"), DEFAULT_MESSAGE)
        self.assertIn("Hạn mức", public_message("provider_quota"))
        self.assertNotEqual(public_message("provider_quota"), public_message("provider_rate_limit"))


class UserFacingTests(unittest.TestCase):
    def test_quota_and_rate_limit_give_specific_abstain(self):
        sources = [{"passage_id": "s1", "text": "n", "legal_identifier": "48/2024/QH15", "effective_date": "2025-07-01",
                    "version": "v1", "status": "CON_HIEU_LUC"}]
        for code, fragment in (("provider_quota", "Hạn mức"), ("provider_rate_limit", "quá tải"),
                               ("provider_timeout", "quá chậm")):
            with self.subTest(code=code):
                result = run_guarded_research(
                    "Điều 9 Luật 48/2024/QH15 quy định gì?", sources, ResearchContext("2025"),
                    assess=Mock(side_effect=SafeProviderError(code)), generate=Mock())
                self.assertEqual((result.status, result.reason), ("abstain", code))
                self.assertIn(fragment, result.message)


if __name__ == "__main__":
    unittest.main()
