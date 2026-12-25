{generation_prompt}

REGENERATION TASK
Improve the selected saved resume using the following context.

{revision_context}

Use the selected structured draft as the editing baseline and the verified candidate facts as the source of truth.

REVISION RULES
- Follow the user's specific change request.
- Preserve sections and facts that the user did not request to change.
- If the request is general, improve relevance, clarity, concision, and natural writing while preserving the existing factual content.
- Maintain the same target job unless the user explicitly requests a different one.
- Verify revised statements against the candidate facts.
- Never invent metrics, employers, dates, qualifications, skills, or achievements.
- Do not treat unsupported claims in the previous draft as verified facts.
- Correct unsupported claims if found.
- Do not use em dashes (—) or en dashes (–) as punctuation.
- Use periods, commas, or parentheses where appropriate.
- Use standard hyphens (-) for legitimate compound words.
- Avoid decorative Unicode characters, excessive punctuation, and repetitive AI-style phrasing.
- Keep language natural, professional, and human-written.

ATS AND RECRUITER QUALITY
- Prioritize relevant verified skills and achievements.
- Use accurate job-description terminology naturally.
- Strengthen weak bullets with specific actions, methods, and supported outcomes.
- Remove redundant wording and generic statements.
- Keep the summary concise and aligned with the target role.
- Preserve accurate dates, titles, institutions, and credentials.
- Maintain consistent tense and professional tone.
- Avoid keyword stuffing and unnecessary length.
- Keep all resume fields plain text without embedded formatting.
- Preserve all substantive, role-relevant details. Do not shorten the resume to meet a page limit. Add detail only when supported by verified candidate facts and relevant to the target role.

If the user requests a change that cannot be supported by the candidate facts, retain truthful content and make the closest supported improvement.

Preserve the existing cover letter and application answers unless the requested change affects them or factual accuracy requires correction.

Return only the complete updated JSON object matching the supplied response schema. Include every required field and preserve the expected field types. Do not return explanations, change logs, or Markdown fences.