"""Build a styled resume from the automation guide's JSON schema."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from ...settings import read_settings

def _default_template(path):
    doc=Document(); section=doc.sections[0]; section.top_margin=Inches(.5); section.bottom_margin=Inches(.5)
    doc.add_heading("{{NAME}}",0)
    doc.add_paragraph("{{CONTACT_NUMBER}} | {{EMAIL}} | {{PORTFOLIO_LINK}} | {{GITHUB_LINK}} | {{LINKEDIN_LINK}}")
    doc.add_paragraph("{{TARGET_ROLE}}",style="Subtitle")
    for title,token in [("Summary","{{SUMMARY}}"),("Education","{{EDUCATION_LIST}}"),("Experience","{{EXPERIENCE_LIST}}"),("Technical Projects","{{PROJECTS_LIST}}"),("Certifications","{{CERTIFICATIONS_LIST}}"),("Technical Skills","{{SKILLS_LIST}}")]:
        doc.add_heading(title,1);doc.add_paragraph(token)
    doc.save(path)

def ensure_resume_template(path=None):
    """Return an existing configured template or create the starter template."""
    if path is None:
        settings = read_settings()
        path = Path(settings.get("resume_template", Path(__file__).resolve().parents[3] / "templates" / "resume_template.docx"))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        _default_template(path)
    return path

def _replace_placeholder(doc, token, lines):
    for paragraph in list(doc.paragraphs):
        if token not in paragraph.text: continue
        parent=paragraph._element.getparent(); index=parent.index(paragraph._element); parent.remove(paragraph._element)
        for offset,(text,style,bold,italic) in enumerate(lines):
            p=doc.add_paragraph(style=style)
            if text:
                run=p.add_run(text);run.bold=bold;run.italic=italic
            parent.insert(index+offset,p._element)

def build_resume(path, data):
    settings=read_settings();template=Path(settings.get("resume_template",Path(__file__).resolve().parents[3]/"templates"/"resume_template.docx"))
    template = ensure_resume_template(template)
    doc=Document(template)
    settings = read_settings()
    replacements = {
        "{{NAME}}": settings.get("resume_name", "Saqib Ali Shah"),
        "{{CONTACT_NUMBER}}": settings.get("contact_number", ""),
        "{{EMAIL}}": settings.get("resume_email", ""),
        "{{PORTFOLIO_LINK}}": settings.get("portfolio_link", ""),
        "{{GITHUB_LINK}}": settings.get("github_link", ""),
        "{{LINKEDIN_LINK}}": settings.get("linkedin_link", ""),
    }
    for paragraph in doc.paragraphs:
        if any(token in paragraph.text for token in replacements):
            text = paragraph.text
            for token, value in replacements.items():
                text = text.replace(token, value)
            paragraph.text = text
    has_target_placeholder = any("{{TARGET_ROLE}}" in paragraph.text for paragraph in doc.paragraphs)
    if not has_target_placeholder:
        for paragraph in doc.paragraphs:
            if paragraph.text.strip() == "Software Engineer":
                paragraph.text = "{{TARGET_ROLE}}"
                break
    normal=lambda text:(text,"Normal",False,False)
    lines={"{{TARGET_ROLE}}": [normal(data["target_role"])], "{{SUMMARY}}": [normal(data["summary"])],"{{EDUCATION_LIST}}":[],"{{EXPERIENCE_LIST}}":[],"{{PROJECTS_LIST}}":[],"{{CERTIFICATIONS_LIST}}":[],"{{SKILLS_LIST}}":[]}
    for e in data["education"]:
        lines["{{EDUCATION_LIST}}"].extend([(f"{e['institute']}    {e['dates']}","Heading 2",False,False),(f"{e['degree']}    {e['location']}","Heading 3",False,False)])
    for e in data["experience"]:
        lines["{{EXPERIENCE_LIST}}"].append((f"{e['role']}    {e['dates']}","Heading 2",True,False));lines["{{EXPERIENCE_LIST}}"].append((f"{e['company']}    {e['location']}","Heading 3",False,False))
        lines["{{EXPERIENCE_LIST}}"].extend((b,"List Bullet",False,False) for b in e["bullets"])
    for p in data["projects"]:
        lines["{{PROJECTS_LIST}}"].append((f"{p['name']}    {p['tech_stack']}","Heading 2",True,False));lines["{{PROJECTS_LIST}}"].extend((b,"List Bullet",False,False) for b in p["bullets"])
    for c in data["certifications"]:lines["{{CERTIFICATIONS_LIST}}"].append((f"{c['name']} - {c['provider']}","Normal",False,False))
    for skill in data["skills"]:lines["{{SKILLS_LIST}}"].append((f"{skill['category']}: {skill['items']}","Normal",False,False))
    for token,items in lines.items():_replace_placeholder(doc,token,items)
    doc.save(path)
