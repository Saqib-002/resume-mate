from docx import Document

def save_draft(path,role,company,content):
    document = Document()
    document.add_heading(f"{role} — {company}", 0)
    for line in content.splitlines():
        document.add_paragraph(line)
    document.save(path)
