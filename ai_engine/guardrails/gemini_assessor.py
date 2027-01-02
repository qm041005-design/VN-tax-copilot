"""Use the existing conservative evidence policy with native Gemini transport."""
from ai_engine.providers.gemini import complete
from .llm_assessor import make_assessor


def assess(safe):
    return make_assessor(complete)(safe)
