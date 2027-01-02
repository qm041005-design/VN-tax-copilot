"""SCRUM-54: token / chi phí / thời gian của provider AI; không rò rỉ nội dung hay khóa."""
import json
import os
import unittest
from unittest.mock import patch

import httpx

from ai_engine.guardrails.llm_assessor import PROMPT
from ai_engine.guardrails.provider_errors import SafeProviderError
from ai_engine.providers import audit, chat_json, gemini

KEY = "secret-test-token-only"
ENV = {"RESEARCH_AI_ENABLED": "true", "RESEARCH_AI_URL": "https://provider.example.test/v1/chat/completions",
       "RESEARCH_AI_MODEL": "test-model", "RESEARCH_AI_API_KEY": KEY}
PRICES = {"RESEARCH_AI_PRICE_INPUT_PER_1M": "0.5", "RESEARCH_AI_PRICE_OUTPUT_PER_1M": "1.5",
          "RESEARCH_AI_PRICE_CURRENCY": "usd"}
MESSAGES = [{"role": "system", "content": "s"}, {"role": "user", "content": "Nội dung nhạy cảm 0123456789"}]
USAGE = {"prompt_tokens": 1200, "completion_tokens": 300, "total_tokens": 1500,
         "completion_tokens_details": {"reasoning_tokens": 64}, "prompt_tokens_details": {"cached_tokens": 200}}


def envelope(finish="stop", model="test-model-2026-01-01", usage=USAGE):
    body = {"choices": [{"finish_reason": finish, "message": {"content": json.dumps({"ok": True})}}], "model": model}
    if usage:
        body["usage"] = usage
    return body


def patched_client(module, handler):
    original = httpx.Client

    def local(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return original(**kwargs)
    return patch.object(module.httpx, "Client", local)


def config():
    return chat_json.ChatConfig("https://provider.example.test/v1/chat/completions", "test-model", KEY)


class MetadataTests(unittest.TestCase):
    def test_usage_and_model_captured(self):
        provider = chat_json.ChatJSON(config(), transport=httpx.MockTransport(lambda r: httpx.Response(200, json=envelope())))
        self.assertEqual(provider(MESSAGES), {"ok": True})
        self.assertEqual(provider.last_metadata, {
            "model_version": "test-model-2026-01-01", "prompt_tokens": 1200, "completion_tokens": 300,
            "total_tokens": 1500, "reasoning_tokens": 64, "cached_tokens": 200, "finish_reason": "stop"})

    def test_missing_usage_is_fine(self):
        provider = chat_json.ChatJSON(config(), transport=httpx.MockTransport(lambda r: httpx.Response(200, json=envelope(usage=None))))
        provider(MESSAGES)
        self.assertNotIn("prompt_tokens", provider.last_metadata)

    def test_tokens_recorded_even_when_output_truncated(self):
        provider = chat_json.ChatJSON(config(), transport=httpx.MockTransport(lambda r: httpx.Response(200, json=envelope(finish="length"))))
        with self.assertRaises(SafeProviderError) as ctx:
            provider(MESSAGES)
        self.assertEqual(ctx.exception.code, "provider_invalid_output")
        self.assertEqual(provider.last_metadata["prompt_tokens"], 1200)
        self.assertNotIn("finish_reason", provider.last_metadata)

    def test_untrusted_values_dropped(self):
        usage = {"prompt_tokens": -5, "completion_tokens": "9", "total_tokens": True}
        provider = chat_json.ChatJSON(config(), transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json=envelope(model="x-" + KEY, usage=usage))))
        provider(MESSAGES)
        self.assertEqual(provider.last_metadata, {"finish_reason": "stop"})


class CompleteEventTests(unittest.TestCase):
    def run_complete(self, handler, extra=None, messages=MESSAGES):
        with patch.dict(os.environ, {**ENV, **(extra or {})}), patched_client(chat_json, handler):
            with audit.audit_scope() as events:
                try:
                    chat_json.complete(messages)
                except SafeProviderError:
                    pass
        return events

    def test_event_has_tokens_latency_and_cost(self):
        (event,) = self.run_complete(lambda r: httpx.Response(200, json=envelope()), PRICES)
        self.assertEqual(event["provider"], "chat_completions")
        self.assertEqual(event["stage"], "generator")
        self.assertEqual(event["endpoint_host"], "provider.example.test")
        self.assertEqual((event["requested_model"], event["model_version"]), ("test-model", "test-model-2026-01-01"))
        self.assertEqual((event["prompt_tokens"], event["completion_tokens"], event["total_tokens"]), (1200, 300, 1500))
        self.assertEqual(event["result"], "json_received")
        self.assertIsInstance(event["duration_ms"], int)
        self.assertAlmostEqual(event["estimated_cost"], 0.00105, places=8)
        self.assertEqual(event["cost_currency"], "USD")

    def test_no_cost_without_prices(self):
        (event,) = self.run_complete(lambda r: httpx.Response(200, json=envelope()),
                                     {"RESEARCH_AI_PRICE_INPUT_PER_1M": "", "RESEARCH_AI_PRICE_OUTPUT_PER_1M": ""})
        self.assertNotIn("estimated_cost", event)

    def test_invalid_price_ignored(self):
        (event,) = self.run_complete(lambda r: httpx.Response(200, json=envelope()),
                                     {"RESEARCH_AI_PRICE_INPUT_PER_1M": "nan", "RESEARCH_AI_PRICE_OUTPUT_PER_1M": "-1"})
        self.assertNotIn("estimated_cost", event)

    def test_assessor_stage_detected(self):
        (event,) = self.run_complete(lambda r: httpx.Response(200, json=envelope()),
                                     messages=[{"role": "system", "content": PROMPT}, {"role": "user", "content": "{}"}])
        self.assertEqual(event["stage"], "assessor")

    def test_error_event_has_code_and_no_tokens(self):
        (event,) = self.run_complete(lambda r: httpx.Response(401, text=KEY))
        self.assertEqual(event["error_code"], "provider_auth")
        self.assertNotIn("prompt_tokens", event)
        self.assertNotIn("result", event)

    def test_disabled_provider_is_recorded(self):
        (event,) = self.run_complete(lambda r: httpx.Response(200, json=envelope()), {"RESEARCH_AI_ENABLED": "false"})
        self.assertEqual(event["error_code"], "provider_disabled")

    def test_events_never_contain_secrets_or_content(self):
        events = self.run_complete(lambda r: httpx.Response(200, json=envelope()), PRICES)
        text = json.dumps(events, ensure_ascii=False)
        for forbidden in (KEY, "Nội dung nhạy cảm", "0123456789", "Authorization"):
            self.assertNotIn(forbidden, text)
        self.assertTrue(set(events[0]) <= audit.ALLOWED_FIELDS)

    def test_record_drops_unknown_fields(self):
        with audit.audit_scope() as events:
            audit.record({"provider": "x", "prompt": "secret", "api_key": KEY, "duration_ms": 5})
        self.assertEqual(events, [{"provider": "x", "duration_ms": 5}])


class SharedScopeAndSummaryTests(unittest.TestCase):
    def test_gemini_uses_same_scope(self):
        self.assertIs(gemini.audit_scope, audit.audit_scope)
        body = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps({"ok": True})}]}}],
                "modelVersion": "gemini-test", "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 50, "totalTokenCount": 150}}
        env = {**ENV, **PRICES}
        with patch.dict(os.environ, env), patched_client(gemini, lambda r: httpx.Response(200, json=body)):
            with audit.audit_scope() as events:
                gemini.complete(MESSAGES)
        (event,) = events
        self.assertEqual((event["provider"], event["promptTokenCount"]), ("google_ai_studio", 100))
        self.assertAlmostEqual(event["estimated_cost"], (100 * 0.5 + 50 * 1.5) / 1e6, places=9)

    def test_summary_totals_across_providers_and_failures(self):
        events = [
            {"provider": "chat_completions", "prompt_tokens": 1200, "completion_tokens": 300, "total_tokens": 1500,
             "duration_ms": 100, "estimated_cost": 0.00105, "cost_currency": "USD", "attempts": 2},
            {"provider": "google_ai_studio", "promptTokenCount": 100, "candidatesTokenCount": 50, "totalTokenCount": 150,
             "duration_ms": 50},
            {"provider": "chat_completions", "error_code": "provider_timeout", "duration_ms": 30000, "attempts": 1},
        ]
        summary = audit.summarize_events(events)
        self.assertEqual((summary["calls"], summary["failed_calls"], summary["retries"]), (3, 1, 1))
        self.assertEqual((summary["prompt_tokens"], summary["completion_tokens"], summary["total_tokens"]), (1300, 350, 1650))
        self.assertEqual(summary["duration_ms"], 30150)
        self.assertEqual((summary["estimated_cost"], summary["cost_currency"]), (0.00105, "USD"))
        self.assertEqual(summary["error_codes"], ["provider_timeout"])

    def test_empty_summary(self):
        summary = audit.summarize_events([])
        self.assertEqual((summary["calls"], summary["total_tokens"], summary["estimated_cost"]), (0, 0, None))


if __name__ == "__main__":
    unittest.main()
