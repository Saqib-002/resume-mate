"""Canonical Gemini response schema and validation."""
import json

STRING = {"type": "STRING"}
STRING_ARRAY = {"type": "ARRAY", "items": STRING}

def object_schema(properties, required):
    return {"type": "OBJECT", "properties": properties, "required": required}

GEMINI_SCHEMA = object_schema(
    {
        "summary": STRING,
        "target_role": STRING,
        "cover_letter_html": STRING,
        "education": {
            "type": "ARRAY",
            "items": object_schema(
                {"institute": STRING, "dates": STRING, "degree": STRING, "location": STRING},
                ["institute", "dates", "degree", "location"],
            ),
        },
        "experience": {
            "type": "ARRAY",
            "items": object_schema(
                {"role": STRING, "dates": STRING, "company": STRING, "location": STRING, "bullets": STRING_ARRAY},
                ["role", "dates", "company", "location", "bullets"],
            ),
        },
        "projects": {
            "type": "ARRAY",
            "items": object_schema(
                {"name": STRING, "tech_stack": STRING, "bullets": STRING_ARRAY},
                ["name", "tech_stack", "bullets"],
            ),
        },
        "certifications": {
            "type": "ARRAY",
            "items": object_schema({"name": STRING, "provider": STRING}, ["name", "provider"]),
        },
        "skills": {
            "type": "ARRAY",
            "items": object_schema({"category": STRING, "items": STRING}, ["category", "items"]),
        },
        "application_answers": {
            "type": "ARRAY",
            "items": object_schema({"question": STRING, "answer": STRING}, ["question", "answer"]),
        },
    },
    ["summary", "target_role", "cover_letter_html", "education", "experience", "projects", "certifications", "skills", "application_answers"],
)

def parse_and_validate(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Gemini response is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Gemini JSON response must be an object.")
    missing = [key for key in GEMINI_SCHEMA["required"] if key not in data]
    if missing:
        raise ValueError("Gemini response is missing required fields: " + ", ".join(missing))
    for key in ("education", "experience", "projects", "certifications", "skills", "application_answers"):
        if not isinstance(data[key], list):
            raise ValueError(f"Gemini field '{key}' must be an array.")
    for key in ("summary", "target_role", "cover_letter_html"):
        if not isinstance(data[key], str):
            raise ValueError(f"Gemini field '{key}' must be text.")
    return data
