"""Convert simple cover-letter HTML into formatted Word paragraphs."""
from html.parser import HTMLParser
from docx import Document

class _LetterParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.blocks=[]; self.text=[]; self.bold=False; self.italic=False; self.list_item=False
    def handle_starttag(self,tag,attrs):
        if tag in {"p","div","li","br"}: self._flush()
        if tag=="li": self.list_item=True
        if tag=="strong" or tag=="b": self.bold=True
        if tag=="em" or tag=="i": self.italic=True
    def handle_endtag(self,tag):
        if tag in {"p","div","li"}: self._flush()
        if tag=="li": self.list_item=False
        if tag in {"strong","b"}: self.bold=False
        if tag in {"em","i"}: self.italic=False
    def handle_data(self,data):
        if data.strip(): self.text.append((data,self.bold,self.italic))
    def _flush(self):
        if self.text:
            self.blocks.append((self.list_item,list(self.text))); self.text.clear()

def html_to_word(path, html):
    parser=_LetterParser(); parser.feed(html); parser._flush()
    document=Document()
    for is_bullet,runs in parser.blocks:
        paragraph=document.add_paragraph(style="List Bullet" if is_bullet else "Normal")
        for text,bold,italic in runs:
            run=paragraph.add_run(text); run.bold=bold; run.italic=italic
    document.save(path)
