"""Keyless regression and opt-in Gemini verification; never label mocks as live."""
import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from ai_engine.guardrails import ResearchContext, run_guarded_research
from ai_engine.guardrails.llm_assessor import PROMPT, make_assessor
from ai_engine.guardrails.provider_errors import SafeProviderError
from ai_engine.synthesis.backend_adapter import make_guarded_generator
from ai_engine.synthesis.prompt_templates import PROMPT_VERSION
from .gemini import GeminiConfig, GeminiJSON


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def offline_cases():
    passage = {'passage_id': 'fixture-1', 'text': 'Dữ liệu giả lập kiểm tra giao thức, không phải luật.',
               'legal_identifier': 'FIXTURE', 'effective_date': '2099-01-01',
               'version': 'fixture-v1', 'status': 'CON_HIEU_LUC'}
    common = {'question': 'Minh họa kiểm tra căn cứ', 'tax_period': '2099',
              'material_facts': 'Tình huống giả lập', 'passages': [passage]}
    return [{**common, 'expected': 'draft'},
            {**common, 'tax_period': None, 'expected': 'clarify'},
            {**common, 'passages': [], 'expected': 'abstain'}]


def mock_response(request):
    body = json.loads(request.content)
    text = body.get('systemInstruction', {}).get('parts', [{}])[0].get('text', '')
    if text == PROMPT:
        value = {'context_complete': True, 'query_supported': True, 'conflicts_resolved': True,
                 'assessments': [{'passage_id': 'fixture-1', 'sufficient': True, 'reason_code': 'sufficient'}]}
    else:
        value = {'status': 'draft', 'sections': {key: [] for key in
                 ('issue', 'facts', 'authority', 'analysis', 'limitations', 'next_steps')},
                 'warnings': ['Chỉ dữ liệu giả lập.'], 'clarification_questions': []}
        for key in ('authority', 'analysis'):
            value['sections'][key] = [{'text': 'Minh họa giả lập.', 'citation_ids': ['fixture-1']}]
    return httpx.Response(200, json={'modelVersion': 'offline-fixture', 'candidates': [
        {'finishReason': 'STOP', 'content': {'parts': [{'text': json.dumps(value)}]}}]})


class BudgetedCompletion:
    def __init__(self, provider, budget):
        self.provider, self.budget, self.events = provider, budget, []

    def __call__(self, messages):
        if len(self.events) >= self.budget:
            raise SafeProviderError('provider_limit')
        event = {'stage': 'assessor' if messages[0]['content'] == PROMPT else 'generator'}
        self.events.append(event)
        started = time.monotonic()
        try:
            value = self.provider(messages)
            event.update(self.provider.last_metadata)
            event['result'] = 'json_received'
            return value
        except SafeProviderError as error:
            event['error_code'] = error.code
            raise
        finally:
            event['duration_ms'] = round((time.monotonic() - started) * 1000)


def validate_cases(cases):
    if not isinstance(cases, list) or len(cases) != 3:
        raise ValueError('Manifest must contain exactly three cases')
    expected = []
    for case in cases:
        if not isinstance(case, dict) or set(case) - {
            'question', 'tax_period', 'material_facts', 'passages', 'expected', 'scenario', 'case_facts'}:
            raise ValueError('Invalid case fields')
        if not isinstance(case.get('question'), str) or not case['question'].strip():
            raise ValueError('Question required')
        if not isinstance(case.get('passages'), list) or not all(isinstance(p, dict) for p in case['passages']):
            raise ValueError('Passages required')
        for key in ('tax_period', 'material_facts', 'scenario'):
            if case.get(key) is not None and not isinstance(case[key], str):
                raise ValueError('Context must be text')
        facts = case.get('case_facts')
        if facts is not None and (not isinstance(facts, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in facts.items())):
            raise ValueError('Case facts must be text')
        expected.append(case.get('expected'))
    if sorted(expected) != ['abstain', 'clarify', 'draft']:
        raise ValueError('Manifest must cover draft, clarify and abstain')
    return cases


def run_cases(cases, completion):
    results = []
    for index, case in enumerate(validate_cases(cases), 1):
        before = len(completion.events)
        result = run_guarded_research(case['question'], case['passages'], ResearchContext(
            case.get('tax_period'), case.get('material_facts'), scenario=case.get('scenario'),
            case_facts=case.get('case_facts')), assess=make_assessor(completion),
            generate=make_guarded_generator(completion))
        events = completion.events[before:]
        passed = result.status == case['expected']
        # Expected draft must actually exercise BOTH remote stages.
        if case['expected'] == 'draft':
            passed = passed and [e['stage'] for e in events] == ['assessor', 'generator'] and all(
                e.get('result') == 'json_received' for e in events)
        # An HTTP failure must never masquerade as a successful evidence refusal.
        passed = passed and not any('error_code' in e for e in events)
        results.append({'case_number': index, 'case_sha256': digest(case), 'expected': case['expected'],
                        'actual': result.status, 'reason': result.reason, 'passed': passed,
                        'calls': events, 'assessment_sha256': digest(result.assessment_records)})
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-cases', type=Path, help='Reviewed manifest; opting in sends redacted data to Google')
    parser.add_argument('--max-calls', type=int, default=4, choices=range(1, 11))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error('Output already exists; choose another filename')
    mode = 'live' if args.live_cases else 'offline'
    try:
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = 'unavailable'
    report = {'mode': mode, 'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'git_base': revision,
              'generator_prompt_version': PROMPT_VERSION, 'assessor_prompt_sha256': hashlib.sha256(PROMPT.encode()).hexdigest(),
              'live_verified': False, 'frontend_backend_acceptance': 'NOT_RUN', 'cases': []}
    report['implementation_sha256'] = digest({
        str(path.relative_to(Path(__file__).resolve().parents[2])): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [Path(__file__).resolve(), Path(__file__).with_name('gemini.py').resolve(),
                     Path(__file__).resolve().parents[1] / 'guardrails' / 'llm_assessor.py',
                     Path(__file__).resolve().parents[1] / 'guardrails' / 'research.py',
                     Path(__file__).resolve().parents[1] / 'synthesis' / 'prompt_templates.py']})
    exit_code = 2
    try:
        if mode == 'live':
            manifest = json.loads(args.live_cases.read_text(encoding='utf-8-sig'))
            if (not isinstance(manifest, dict) or manifest.get('synthetic') is not False or
                not isinstance(manifest.get('reviewed_by'), str) or not manifest['reviewed_by'].strip()):
                raise ValueError('Reviewed non-synthetic manifest required')
            cases = validate_cases(manifest['cases'])
            report['manifest_sha256'] = digest(manifest)
            config = GeminiConfig.from_env()
            provider = GeminiJSON(config)
        else:
            cases = offline_cases()
            config = GeminiConfig('offline-fixture', 'not-a-real-key')
            provider = GeminiJSON(config, transport=httpx.MockTransport(mock_response))
        report['requested_model'] = config.model
        completion = BudgetedCompletion(provider, args.max_calls)
        report['cases'] = run_cases(cases, completion)
        passed = all(case['passed'] for case in report['cases'])
        report['outcome'] = 'PASS' if passed else 'FAIL'
        report['live_verified'] = mode == 'live' and passed
        exit_code = 0 if passed else 1
    except SafeProviderError as error:
        report.update(outcome='BLOCKED', error_code=error.code)
    except (OSError, ValueError, TypeError, KeyError):
        report.update(outcome='BLOCKED', error_code='invalid_manifest_or_input')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"{mode}: {report['outcome']}; live_verified={report['live_verified']}; report={args.output}")
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
