import json
import socket
import time
import urllib.error
import urllib.request
from ..credentials import KeyStore
from ...settings import read_settings
from .knowledge_base import format_questions, read_facts
from ..generation.schema import GEMINI_SCHEMA, parse_and_validate
from ..generation.prompt_templates import GENERATION_PROMPT, REGENERATION_PROMPT

def generate_draft(job,instruction=""):
    keys=KeyStore.list_keys()
    if not keys:raise RuntimeError("Add at least one Gemini API key in Settings before processing.")
    settings = read_settings()
    values = {
        "role": job.role,
        "company": job.company,
        "email": job.email,
        "cover_letter": job.cover_letter,
        "job_description": job.description,
        "questions": format_questions(job),
        "candidate_facts": read_facts(),
        "revision_context": instruction or "No previous draft. Create the first draft.",
    }
    generation_template = settings.get("generation_prompt", GENERATION_PROMPT)
    regeneration_template = settings.get("regeneration_prompt", REGENERATION_PROMPT)
    template = regeneration_template if instruction.strip() else generation_template
    values["generation_prompt"] = _render_template(generation_template, values)
    prompt = _render_template(template, values)
    model=settings.get("gemini_model","gemini-2.5-flash");last_error=""
    for attempt in range(len(keys)*2):
        label,key=keys[attempt%len(keys)];url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload=json.dumps({"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.4,"responseMimeType":"application/json","responseSchema":GEMINI_SCHEMA}}).encode()
        request=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json"},method="POST")
        try:
            with urllib.request.urlopen(request,timeout=300) as response:raw_response=response.read()
            data=json.loads(raw_response)
            response_text = data["candidates"][0]["content"]["parts"][0]["text"]
            validated = parse_and_validate(response_text)
            return json.dumps(validated, ensure_ascii=False)
        except urllib.error.HTTPError as exc:
            try:body=exc.read().decode("utf-8",errors="replace")
            except Exception:body="<response body unavailable>"
            last_error=f"{label}: HTTP {exc.code} {exc.reason}; Gemini response: {body or '<empty response body>'}"
            if exc.code not in (429,500,502,503,504):raise RuntimeError(last_error) from exc
            time.sleep(min(2**(attempt%4),8))
        except (urllib.error.URLError,TimeoutError,socket.timeout) as exc:
            reason=getattr(exc,"reason",exc)
            if isinstance(reason,TimeoutError) or "timed out" in str(reason).lower():
                last_error=f"{label}: Gemini did not respond within 5 minutes; no response body was received."
            else:last_error=f"{label}: network error: {reason}"
            time.sleep(min(2**(attempt%4),8))
        except (KeyError,IndexError,json.JSONDecodeError) as exc:
            body=raw_response.decode("utf-8",errors="replace") if "raw_response" in locals() else "<response body unavailable>"
            last_error=f"{label}: Gemini returned an unexpected response structure: {exc}; raw response: {body}"
            time.sleep(min(2**(attempt%4),8))
    raise RuntimeError(f"All configured Gemini keys failed or were rate limited: {last_error}")

def _render_template(template, values):
    rendered = template
    # Replace only known tokens so ordinary JSON braces in a custom prompt remain safe.
    for name, value in values.items():
        rendered = rendered.replace("{" + name + "}", str(value))
    return rendered
