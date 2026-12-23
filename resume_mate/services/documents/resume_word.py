"""Build a styled resume from the automation guide's JSON schema."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
from docx.text.run import Run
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
    settings = read_settings()
    paragraph_indent = float(settings.get("resume_paragraph_indent", 0.25))
    bullet_indent = float(settings.get("resume_bullet_indent", 0.25))
    bullet_hanging_indent = float(settings.get("resume_bullet_hanging_indent", 0.1))
    if settings.get("resume_bullet_indent_mode") != "additional":
        bullet_indent = max(0, bullet_indent - paragraph_indent)
    if token == "{{SUMMARY}}" and not settings.get("resume_indent_summary", False):
        paragraph_indent = 0
    for paragraph in list(doc.paragraphs):
        if token not in paragraph.text: continue
        parent=paragraph._element.getparent(); index=parent.index(paragraph._element); parent.remove(paragraph._element)
        for offset,line in enumerate(lines):
            text,style,bold,italic = line[:4]
            p=doc.add_paragraph(style=style)
            if style == "List Bullet":
                p.paragraph_format.left_indent = Inches(paragraph_indent + bullet_indent)
                p.paragraph_format.first_line_indent = Inches(-min(bullet_hanging_indent, paragraph_indent + bullet_indent))
            else:
                p.paragraph_format.left_indent = Inches(paragraph_indent)
            if isinstance(text, list):
                p.paragraph_format.line_spacing = text[0][5]
                p.paragraph_format.space_before = Pt(text[0][6])
                p.paragraph_format.space_after = Pt(text[0][7])
                for value, run_bold, run_italic, run_underline, run_size, _run_line_height, _run_space_before, _run_space_after in text:
                    run = p.add_run(value)
                    run.bold = run_bold
                    run.italic = run_italic
                    run.underline = run_underline
                    run.font.size = Pt(run_size)
            elif text:
                run=p.add_run(text)
                if bold is not None: run.bold=bold
                if italic is not None: run.italic=italic
            parent.insert(index+offset,p._element)

def _replace_text_in_paragraph(paragraph, token, value, run_style=None):
    """Replace a token across Word text nodes, retaining its original run formatting."""
    while token in paragraph.text:
        nodes = paragraph._p.xpath(".//w:t")
        starts, full_text = [], ""
        for index, node in enumerate(nodes):
            starts.append((len(full_text), index))
            full_text += node.text or ""
        token_start = full_text.find(token)
        if token_start < 0:
            return
        token_end = token_start + len(token)
        first_index = max((i for start, i in starts if start <= token_start), default=0)
        last_index = max((i for start, i in starts if start < token_end), default=first_index)
        first, last = nodes[first_index], nodes[last_index]
        prefix = (first.text or "")[:token_start - starts[first_index][0]]
        suffix = (last.text or "")[token_end - starts[last_index][0]:]
        if first_index == last_index:
            first.text = prefix + value + suffix
        else:
            first.text = prefix + value
            last.text = suffix
            for index in range(first_index + 1, last_index):
                nodes[index].text = ""
        if run_style is not None:
            run = Run(first.getparent(), paragraph)
            run.bold = run_style["bold"]
            run.italic = run_style["italic"]
            run.underline = run_style["underline"]
            run.font.size = Pt(run_style["size"])
            if paragraph.paragraph_format.line_spacing is None:
                paragraph.paragraph_format.line_spacing = run_style["line_height"]
                paragraph.paragraph_format.space_before = Pt(run_style["space_before"])
                paragraph.paragraph_format.space_after = Pt(run_style["space_after"])

def build_resume(path, data):
    settings=read_settings();template=Path(settings.get("resume_template",Path(__file__).resolve().parents[3]/"templates"/"resume_template.docx"))
    template = ensure_resume_template(template)
    doc=Document(template)
    settings = read_settings()
    def field_style(key, default_bold=False, default_italic=False, default_size=12):
        value = settings.get("resume_styles", {}).get(key, {})
        defaults = {
            "contact_email": {"underline": True}, "contact_portfolio": {"underline": True},
            "contact_github": {"underline": True}, "contact_linkedin": {"underline": True},
        }.get(key, {})
        return (bool(value.get("bold", default_bold)), bool(value.get("italic", default_italic)),
                bool(value.get("underline", defaults.get("underline", False))), int(value.get("size", default_size)),
                float(value.get("line_height", 1.0)), int(value.get("space_before", 0)), int(value.get("space_after", 0)))
    def styled_run(text, key, default_bold=False, default_italic=False, default_size=12):
        bold, italic, underline, size, line_height, space_before, space_after = field_style(key, default_bold, default_italic, default_size)
        return (text, bold, italic, underline, size, line_height, space_before, space_after)
    replacements = {
        "{{NAME}}": settings.get("resume_name", "Saqib Ali Shah"),
        "{{CONTACT_NUMBER}}": settings.get("contact_number", ""),
        "{{EMAIL}}": settings.get("resume_email", ""),
        "{{PORTFOLIO_LINK}}": settings.get("portfolio_link", ""),
        "{{GITHUB_LINK}}": settings.get("github_link", ""),
        "{{LINKEDIN_LINK}}": settings.get("linkedin_link", ""),
    }
    for paragraph in doc.paragraphs:
        for token, value in replacements.items():
            if token in paragraph.text:
                style_key = {
                    "{{CONTACT_NUMBER}}": "contact_number", "{{EMAIL}}": "contact_email",
                    "{{PORTFOLIO_LINK}}": "contact_portfolio", "{{GITHUB_LINK}}": "contact_github",
                    "{{LINKEDIN_LINK}}": "contact_linkedin",
                }.get(token)
                style = None
                if style_key:
                    bold, italic, underline, size, line_height, space_before, space_after = field_style(style_key)
                    style = {"bold": bold, "italic": italic, "underline": underline, "size": size, "line_height": line_height, "space_before": space_before, "space_after": space_after}
                _replace_text_in_paragraph(paragraph, token, value.strip(), style)
    target_role = data["target_role"]
    target_paragraph = next((p for p in doc.paragraphs if "{{TARGET_ROLE}}" in p.text), None)
    if target_paragraph is not None:
        _replace_text_in_paragraph(target_paragraph, "{{TARGET_ROLE}}", target_role)
    has_target_placeholder = any("{{TARGET_ROLE}}" in paragraph.text for paragraph in doc.paragraphs)
    if not has_target_placeholder:
        for paragraph in doc.paragraphs:
            if paragraph.text.strip() == "Software Engineer":
                paragraph.text = "{{TARGET_ROLE}}"
                break
    normal=lambda text:(text,"Normal",False,False)
    lines={"{{SUMMARY}}": [normal(data["summary"])],"{{EDUCATION_LIST}}":[],"{{EXPERIENCE_LIST}}":[],"{{PROJECTS_LIST}}":[],"{{CERTIFICATIONS_LIST}}":[],"{{SKILLS_LIST}}":[]}
    for e in data["education"]:
        institute = [styled_run(e["institute"], "education_institute", True, False, 12), styled_run(" - " + e["dates"], "education_date", True, False, 12)]
        degree = [styled_run(e["degree"], "education_degree", False, False, 12), styled_run(" - " + e["location"], "education_location", False, False, 12)]
        lines["{{EDUCATION_LIST}}"].extend([(institute,"Heading 2",None,None),(degree,"Heading 3",None,None)])
    for e in data["experience"]:
        role = [styled_run(e["role"], "experience_role", True, False, 12), styled_run(" - " + e["dates"], "experience_date", True, False, 12)]
        company = [styled_run(e["company"], "experience_company", False, False, 12), styled_run(" - " + e["location"], "experience_location", False, False, 12)]
        lines["{{EXPERIENCE_LIST}}"].append((role,"Heading 2",None,None));lines["{{EXPERIENCE_LIST}}"].append((company,"Heading 3",None,None))
        lines["{{EXPERIENCE_LIST}}"].extend((b,"List Bullet",False,False) for b in e["bullets"])
    for p in data["projects"]:
        runs = [styled_run(p["name"], "project_name", True, False, 12)]
        if p["tech_stack"].strip(): runs.append(styled_run(" - " + p["tech_stack"], "project_tech_stack"))
        lines["{{PROJECTS_LIST}}"].append((runs,"Normal",None,None));lines["{{PROJECTS_LIST}}"].extend((b,"List Bullet",False,False) for b in p["bullets"])
    for c in data["certifications"]:
        runs = [styled_run(c["name"], "certification_name", True)]
        if c["provider"].strip(): runs.append(styled_run(" - " + c["provider"], "certification_provider"))
        lines["{{CERTIFICATIONS_LIST}}"].append((runs,"Normal",None,None))
    for skill in data["skills"]:
        runs = [styled_run(skill["category"] + ": ", "skill_category", True), styled_run(skill["items"], "skill_items")]
        lines["{{SKILLS_LIST}}"].append((runs,"Normal",None,None))
    for token,items in lines.items():_replace_placeholder(doc,token,items)
    doc.save(path)
