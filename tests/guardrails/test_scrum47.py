import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from ai_engine.providers.gemini import GeminiConfig, GeminiJSON
from ai_engine.providers.validate_scrum47 import BudgetedCompletion, main, offline_cases, run_cases, mock_response
from ai_engine.guardrails.provider_errors import SafeProviderError

MESSAGES = [{'role': 'system', 'content': 'JSON only'}, {'role': 'user', 'content': 'Test'}]


def envelope(text='{"ok":true}', reason='STOP'):
    return {'modelVersion': 'gemini-test', 'candidates': [{'finishReason': reason, 'content': {'parts': [{'text': text}]}}]}


class GeminiTests(unittest.TestCase):
    def client(self, handler):
        return GeminiJSON(GeminiConfig('test-model', 'secret-marker'), transport=httpx.MockTransport(handler))

    def test_native_contract(self):
        def handler(request):
            self.assertEqual(str(request.url), 'https://generativelanguage.googleapis.com/v1beta/models/test-model:generateContent')
            self.assertEqual(request.headers['x-goog-api-key'], 'secret-marker')
            self.assertNotIn('authorization', request.headers)
            body = json.loads(request.content)
            self.assertEqual(body['systemInstruction']['parts'][0]['text'], 'JSON only')
            self.assertEqual(body['contents'][0]['role'], 'user')
            self.assertEqual(body['generationConfig']['responseMimeType'], 'application/json')
            return httpx.Response(200, json=envelope())
        client = self.client(handler)
        self.assertEqual(client(MESSAGES), {'ok': True})
        self.assertEqual(client.last_metadata['model_version'], 'gemini-test')
        self.assertNotIn('secret-marker', repr(client.config))

    def test_status_and_network_errors_safe_no_retry(self):
        for status, code in [(401, 'provider_auth'), (403, 'provider_auth'), (429, 'provider_rate_limit'),
                             (500, 'provider_http'), (302, 'provider_http')]:
            calls = []
            def handler(request):
                calls.append(1)
                return httpx.Response(status, text='secret-marker private@example.test')
            with self.subTest(status=status), self.assertRaises(SafeProviderError) as error:
                self.client(handler)(MESSAGES)
            self.assertEqual(str(error.exception), code)
            self.assertEqual(len(calls), 1)
        for error_type, code in [(httpx.ReadTimeout, 'provider_timeout'), (httpx.ConnectError, 'provider_network')]:
            def fail(request):
                raise error_type('secret-marker')
            with self.assertRaises(SafeProviderError) as error:
                self.client(fail)(MESSAGES)
            self.assertEqual(str(error.exception), code)

    def test_bad_output_and_blocking(self):
        for value in [envelope('bad'), envelope('{"x":1,"x":2}'), envelope('[]'), envelope('{"x":NaN}'),
                      envelope(reason='MAX_TOKENS'), {'promptFeedback': {'blockReason': 'SAFETY'}},
                      {'candidates': []}, {'candidates': None}]:
            with self.subTest(value=value), self.assertRaises(SafeProviderError) as error:
                self.client(lambda r: httpx.Response(200, json=value))(MESSAGES)
            self.assertEqual(error.exception.code, 'provider_invalid_output')

    def test_thought_excluded_and_function_rejected(self):
        value = envelope()
        value['candidates'][0]['content']['parts'].insert(0, {'thought': True, 'text': 'private thought'})
        self.assertEqual(self.client(lambda r: httpx.Response(200, json=value))(MESSAGES), {'ok': True})
        value['candidates'][0]['content']['parts'] = [{'functionCall': {'name': 'unsafe'}}]
        with self.assertRaises(SafeProviderError):
            self.client(lambda r: httpx.Response(200, json=value))(MESSAGES)

    def test_config_and_limits(self):
        for name in ['../other', 'models/a', '', 'a?key=x']:
            with self.assertRaises(SafeProviderError):
                GeminiConfig(name, 'secret')
        with patch.dict(os.environ, {'RESEARCH_AI_ENABLED': 'false'}):
            with self.assertRaises(SafeProviderError) as error:
                GeminiConfig.from_env()
            self.assertEqual(error.exception.code, 'provider_disabled')
        with self.assertRaises(SafeProviderError) as error:
            self.client(lambda r: self.fail('must not call'))([{'role': 'user', 'content': 'a' * 256001}])
        self.assertEqual(error.exception.code, 'provider_limit')
        with self.assertRaises(SafeProviderError):
            self.client(lambda r: httpx.Response(200, content=b'x' * 1000001))(MESSAGES)


class ValidationTests(unittest.TestCase):
    def test_three_flows_actual_native_transport_mock(self):
        completion = BudgetedCompletion(GeminiJSON(GeminiConfig('fixture', 'secret'),
                                         transport=httpx.MockTransport(mock_response)), 4)
        results = run_cases(offline_cases(), completion)
        self.assertEqual([r['actual'] for r in results], ['draft', 'clarify', 'abstain'])
        self.assertTrue(all(r['passed'] for r in results))
        self.assertEqual([len(r['calls']) for r in results], [2, 0, 0])

    def test_error_cannot_count_as_expected_refusal(self):
        cases = offline_cases()
        cases[0]['expected'], cases[2]['expected'] = 'abstain', 'draft'
        completion = BudgetedCompletion(self._failing_provider(), 4)
        results = run_cases(cases, completion)
        self.assertFalse(results[0]['passed'])
        self.assertNotIn('secret-marker', json.dumps(results))

    def _failing_provider(self):
        return GeminiJSON(GeminiConfig('fixture', 'secret-marker'), transport=httpx.MockTransport(
            lambda r: httpx.Response(403, text='secret-marker')))

    def test_budget_stops_second_call(self):
        provider = GeminiJSON(GeminiConfig('fixture', 'secret'), transport=httpx.MockTransport(mock_response))
        completion = BudgetedCompletion(provider, 1)
        result = run_cases(offline_cases(), completion)[0]
        self.assertEqual(result['actual'], 'abstain')
        self.assertFalse(result['passed'])
        self.assertEqual(len(completion.events), 1)

    def test_offline_report_never_live(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'report.json'
            self.assertEqual(main(['--output', str(output)]), 0)
            report = json.loads(output.read_text(encoding='utf-8'))
            self.assertFalse(report['live_verified'])
            self.assertEqual(report['frontend_backend_acceptance'], 'NOT_RUN')
            self.assertNotIn('material_facts', output.read_text())

    def test_no_key_live_blocked_without_network(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest, output = Path(folder) / 'cases.json', Path(folder) / 'report.json'
            manifest.write_text(json.dumps({'synthetic': False, 'reviewed_by': 'reviewer', 'cases': offline_cases()}))
            with patch.dict(os.environ, {'RESEARCH_AI_ENABLED': 'true', 'RESEARCH_AI_MODEL': 'model',
                                         'RESEARCH_AI_API_KEY': ''}), patch('httpx.Client', side_effect=AssertionError('no network')):
                self.assertEqual(main(['--live-cases', str(manifest), '--output', str(output)]), 2)
            report = json.loads(output.read_text())
            self.assertEqual(report['outcome'], 'BLOCKED')
            self.assertFalse(report['live_verified'])
