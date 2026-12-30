"""Local demo: only constrain the OpenAI wire format. Guardrail validation remains authoritative."""
import json
from ai_engine.guardrails.contract import SECTION_NAMES

def obj(**fields):
    return dict(type="object", properties=fields, additionalProperties=False, required=list(fields))

def array(items):
    return dict(type="array", items=items)

def constrain(payload):
    from ai_engine.guardrails.llm_assessor import PROMPT, REASONS
    messages = payload["messages"]
    assessing = messages[0]["content"] == PROMPT
    flag = {"type": "boolean"}
    text = {"type": "string"}
    if assessing:
        ids = [p["passage_id"] for p in json.loads(messages[1]["content"])["passages"]]
        assessment = obj(sufficient={"type":["boolean","null"]},reason_code={"type":"string","enum":sorted(REASONS)})
        schema = obj(context_complete=flag, query_supported=flag, conflicts_resolved=flag,
                     assessments=obj(**{k:assessment for k in ids}))
    else:
        block = obj(text=text,citation_ids=array(text))
        schema = obj(status={"type":"string","enum":["draft","clarify","abstain"]},
                     sections=obj(**{k:array(block) for k in SECTION_NAMES}),
                     clarification_questions=array(text),warnings=array(text))
    payload["response_format"] = dict(type="json_schema",json_schema=dict(name="assessment" if assessing else "tax_answer",strict=True,schema=schema))
    return assessing

def unpack(result):
    entries=result.get("assessments")
    if not isinstance(entries,dict) or any(not isinstance(v,dict) or set(v)!={"sufficient","reason_code"} for v in entries.values()):
        raise ValueError("invalid per-source assessment")
    result["assessments"]=[dict(passage_id=k,**v) for k,v in entries.items()]
    return result
