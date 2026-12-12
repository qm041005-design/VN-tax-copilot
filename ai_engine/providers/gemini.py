"""Native Gemini generateContent transport. Called only behind server guardrails."""
import json
import os
import re
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

import httpx
from dotenv import dotenv_values

from .chat_json import ChatConfig, MAX_REQUEST_BYTES, MAX_RESPONSE_BYTES, json_object
from ai_engine.guardrails.provider_errors import SafeProviderError

HOST = 'https://generativelanguage.googleapis.com/v1beta/models/'
_AUDIT = ContextVar('gemini_request_audit', default=None)


@contextmanager
def audit_scope():
    events = []
    token = _AUDIT.set(events)
    try:
        yield events
    finally:
        _AUDIT.reset(token)


MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z')


@dataclass(frozen=True)
class GeminiConfig:
    model: str
    api_key: str = field(repr=False)
    timeout: float = 30
    max_tokens: int = 4096

    def __post_init__(self):
        if not isinstance(self.model, str) or not MODEL.fullmatch(self.model):
            raise SafeProviderError('provider_configuration')
        ChatConfig(HOST, self.model, self.api_key, self.timeout, self.max_tokens)

    @classmethod
    def from_env(cls):
        env = {**dotenv_values('.env'), **os.environ}
        if str(env.get('RESEARCH_AI_ENABLED', '')).lower() != 'true':
            raise SafeProviderError('provider_disabled')
        try:
            return cls(str(env.get('RESEARCH_AI_MODEL') or ''), str(env.get('RESEARCH_AI_API_KEY') or ''),
                       float(env.get('RESEARCH_AI_TIMEOUT', '30')), int(env.get('RESEARCH_AI_MAX_TOKENS', '4096')))
        except (ValueError, TypeError):
            raise SafeProviderError('provider_configuration') from None


class GeminiJSON:
    def __init__(self, config, *, transport=None):
        self.config, self.transport = config, transport
        self.last_metadata = {}

    def __call__(self, messages):
        self.last_metadata = {}
        if not isinstance(messages, list) or not messages:
            raise SafeProviderError('provider_configuration')
        system, contents = [], []
        for message in messages:
            if (not isinstance(message, dict) or set(message) != {'role', 'content'} or
                message['role'] not in ('system', 'user', 'assistant') or not isinstance(message['content'], str)):
                raise SafeProviderError('provider_configuration')
            part = {'text': message['content']}
            if message['role'] == 'system':
                system.append(part)
            else:
                contents.append({'role': 'model' if message['role'] == 'assistant' else 'user', 'parts': [part]})
        if not contents:
            raise SafeProviderError('provider_configuration')
        payload = {'contents': contents, 'generationConfig': {
            'responseMimeType': 'application/json', 'maxOutputTokens': self.config.max_tokens}}
        if system:
            payload['systemInstruction'] = {'parts': system}
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        if len(body) > MAX_REQUEST_BYTES:
            raise SafeProviderError('provider_limit')
        try:
            with httpx.Client(timeout=self.config.timeout, trust_env=False, follow_redirects=False,
                              transport=self.transport) as client:
                with client.stream('POST', HOST + self.config.model + ':generateContent', content=body,
                                   headers={'x-goog-api-key': self.config.api_key, 'Content-Type': 'application/json'}) as response:
                    status = response.status_code
                    if status in (401, 403):
                        raise SafeProviderError('provider_auth')
                    if status == 429:
                        raise SafeProviderError('provider_rate_limit')
                    if not 200 <= status < 300:
                        raise SafeProviderError('provider_http')
                    chunks, size = [], 0
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > MAX_RESPONSE_BYTES:
                            raise SafeProviderError('provider_limit')
                        chunks.append(chunk)
                    envelope = json_object(b''.join(chunks))
            if envelope.get('promptFeedback', {}).get('blockReason'):
                raise ValueError('blocked')
            candidates = envelope['candidates']
            if not isinstance(candidates, list) or len(candidates) != 1:
                raise ValueError('candidate count')
            candidate = candidates[0]
            if candidate['finishReason'] != 'STOP':
                raise ValueError('incomplete output')
            parts = candidate['content']['parts']
            if not isinstance(parts, list) or not parts:
                raise ValueError('parts required')
            texts = []
            for part in parts:
                if not isinstance(part, dict):
                    raise ValueError('part')
                if part.get('thought') is True:
                    continue
                if not isinstance(part.get('text'), str) or set(part) - {'text', 'thought', 'thoughtSignature'}:
                    raise ValueError('non-text output')
                texts.append(part['text'])
            result = json_object(''.join(texts))
            # Allowlist audit fields. Never save response bodies or thought text.
            version = envelope.get('modelVersion')
            metadata = {'finish_reason': 'STOP'}
            if isinstance(version, str) and MODEL.fullmatch(version) and self.config.api_key not in version:
                metadata['model_version'] = version
            usage = envelope.get('usageMetadata', {})
            if isinstance(usage, dict):
                for key in ('promptTokenCount', 'candidatesTokenCount', 'totalTokenCount', 'thoughtsTokenCount'):
                    value = usage.get(key)
                    if type(value) is int and value >= 0:
                        metadata[key] = value
            self.last_metadata = metadata
            return result
        except SafeProviderError:
            raise
        except httpx.TimeoutException:
            raise SafeProviderError('provider_timeout') from None
        except httpx.HTTPError:
            raise SafeProviderError('provider_network') from None
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
            raise SafeProviderError('provider_invalid_output') from None


def complete(messages):
    """RESEARCH_COMPLETION=ai_engine.providers.gemini:complete (API key stays server-side)."""
    from ai_engine.guardrails.llm_assessor import PROMPT
    event = {'provider': 'google_ai_studio',
             'stage': 'assessor' if messages and messages[0].get('content') == PROMPT else 'generator'}
    started = time.monotonic()
    try:
        config = GeminiConfig.from_env()
        event['requested_model'] = config.model
        provider = GeminiJSON(config)
        result = provider(messages)
        event.update(provider.last_metadata)
        event['result'] = 'json_received'
        return result
    except SafeProviderError as error:
        event['error_code'] = error.code
        raise
    finally:
        event['duration_ms'] = round((time.monotonic() - started) * 1000)
        events = _AUDIT.get()
        if events is not None:
            events.append(event)
