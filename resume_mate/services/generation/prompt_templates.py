"""Default prompt templates. User edits are stored in application settings."""
GENERATION_PROMPT = """Create a truthful tailored resume and optional cover letter using only candidate facts below. Return JSON matching the supplied schema exactly. Never invent facts. Keep resume keys identical to the schema. Set target_role to a concise professional resume headline tailored to the job description; do not use the company name. Put the cover letter in the single cover_letter_html string field as simple HTML (p, strong, em, ul, li, br only); leave it empty if cover letter is No. Return one application_answers item for each supplied question, preserving wording and answering separately. Application answers are app-only and must not be placed into resume or cover letter.
Role: {role}
Company: {company}
Email: {email}
Cover letter requested: {cover_letter}
Job description:
{job_description}
Application questions:
{questions}
Candidate facts:
{candidate_facts}"""

REGENERATION_PROMPT = """{generation_prompt}

REGENERATION CONTEXT:
{revision_context}
Use the selected saved version as the base. Apply the requested changes and preserve sections not mentioned."""

AVAILABLE_PLACEHOLDERS = "{role}, {company}, {email}, {cover_letter}, {job_description}, {questions}, {candidate_facts}, {revision_context}, {generation_prompt}"
