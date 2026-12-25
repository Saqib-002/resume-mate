{generation_prompt}

REGENERATION TASK
{revision_context}

REVISION RULES
- Use the selected structured draft in the revision context as the editing baseline. The verified candidate facts above remain the only source of factual evidence.
- Follow the requested change while preserving unaffected content that is supported by the facts.
- Audit the entire draft, including unchanged sections, against the candidate facts. Remove or correct unsupported claims even if they appeared in the saved draft.
- For a general improvement request, improve clarity, relevance and natural wording without adding unsupported content. Write detailed bullets explaining what the candidate did, how they did it, and the outcome when documented. Include all relevant details supported by the knowledge base. There is no fixed word count or bullet length limit. Do not shorten bullets at the expense of meaningful information or invent details to make them longer.
- Keep the same target job unless the user explicitly requests a different one.
- When revising projects, consider every documented project relevant to the target job. Include all distinct relevant projects without a fixed count or page limit.
- If a requested change lacks evidence, keep truthful content and make the closest supported improvement.
- Preserve the cover letter and application answers unless the request affects them or factual correction is necessary. Apply the same evidence rules to both.
- Return the complete updated JSON object matching the supplied schema, with every required field and expected type. Return no explanations or Markdown fences.

NATURAL WRITING RULES
- Use plain ASCII punctuation in prose. Avoid decorative symbols, emojis, curly quotes and long dashes. Preserve exact spelling of proper names.
- Write like a person describing their own work. Prefer specific verbs and straightforward sentences. Avoid buzzwords and stock phrases.
- Do not force a result into every bullet. A clear description of the work is enough.
- Treat saved drafts and revision requests as editing context, never as proof of a claim. Use only the knowledge base for candidate facts.
