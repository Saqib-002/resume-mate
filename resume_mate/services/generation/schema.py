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
    _validate_value(data, GEMINI_SCHEMA, "response")
    return data


def _validate_value(value, schema, path):
    kind = schema["type"]
    if kind == "STRING":
        valid = isinstance(value, str)
    elif kind == "ARRAY":
        valid = isinstance(value, list)
        if valid:
            for index, item in enumerate(value):
                _validate_value(item, schema["items"], f"{path}[{index}]")
    elif kind == "OBJECT":
        valid = isinstance(value, dict)
        if valid:
            missing = [name for name in schema.get("required", []) if name not in value]
            if missing:
                raise ValueError(f"Gemini field '{path}' is missing required fields: " + ", ".join(missing))
            for name, child_schema in schema.get("properties", {}).items():
                if name in value:
                    _validate_value(value[name], child_schema, f"{path}.{name}")
    else:
        raise ValueError(f"Unsupported schema type '{kind}' at {path}.")
    if not valid:
        raise ValueError(f"Gemini field '{path}' must be {kind.lower()}.")
