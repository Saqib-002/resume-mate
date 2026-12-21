from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[3]
KNOWLEDGE_BASE_DIR = APP_ROOT / "knowledge_base"

def read_facts():
    if not KNOWLEDGE_BASE_DIR.is_dir():
        raise FileNotFoundError(f"Candidate knowledge base folder not found: {KNOWLEDGE_BASE_DIR}")
    files = sorted(KNOWLEDGE_BASE_DIR.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No Markdown fact files found in {KNOWLEDGE_BASE_DIR}")
    return "\n".join(
        f"\n### {path.name}\n{path.read_text(encoding='utf-8')}" for path in files
    )

def format_questions(job):
    if not job.application_questions:return "None provided."
    return "\n".join(f"{i}. Question: {item.question}\n   Existing answer/context: {item.answer or '[none]'}" for i,item in enumerate(job.application_questions,1))
