"""Real document import/export shared by CV and report dialogs."""
from pathlib import Path
from xml.sax.saxutils import escape


def read_document(path):
    path = Path(path)
    if path.suffix.lower() == '.pdf':
        from pypdf import PdfReader
        text = '\n'.join(page.extract_text() or '' for page in PdfReader(path).pages)
    elif path.suffix.lower() == '.docx':
        from docx import Document
        doc = Document(path)
        text = '\n'.join(p.text for p in doc.paragraphs)
        text += '\n' + '\n'.join(' | '.join(c.text for c in row.cells) for table in doc.tables for row in table.rows)
    elif path.suffix.lower() == '.txt':
        text = path.read_text(encoding='utf-8-sig')
    else:
        raise ValueError('Supported formats: PDF, DOCX and UTF-8 text.')
    if not text.strip():
        raise ValueError('No readable text found. Scanned PDFs need OCR first.')
    return text


def write_document(path, text):
    path = Path(path)
    if path.suffix.lower() == '.txt':
        path.write_text(text, encoding='utf-8')
    elif path.suffix.lower() == '.docx':
        from docx import Document
        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        doc.save(path)
    elif path.suffix.lower() == '.pdf':
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        style = getSampleStyleSheet()['BodyText']
        candidates = [Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'), Path('C:/Windows/Fonts/arial.ttf')]
        for font in candidates:
            if font.exists():
                if 'CareerUnicode' not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont('CareerUnicode', str(font)))
                style.fontName = 'CareerUnicode'
                break
        story = [Paragraph(escape(line), style) if line.strip() else Spacer(1, 8) for line in text.splitlines()]
        SimpleDocTemplate(str(path)).build(story or [Spacer(1, 8)])
    else:
        raise ValueError('Unsupported export format')
    return str(path)
