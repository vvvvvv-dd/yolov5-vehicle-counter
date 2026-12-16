"""Create a Chinese PDF report from the reviewed Markdown source."""
from pathlib import Path
from html import escape
import re
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from PIL import Image as PILImage

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'docs/实验报告.md'
pdfmetrics.registerFont(TTFont('Chinese', 'C:/Windows/Fonts/msyh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('ChineseBold', 'C:/Windows/Fonts/msyhbd.ttc', subfontIndex=0))
styles = {
    'body': ParagraphStyle('Body', fontName='Chinese', fontSize=9.4, leading=14.4, spaceAfter=7, wordWrap='CJK'),
    'title': ParagraphStyle('Title', fontName='ChineseBold', fontSize=20, leading=28, spaceAfter=12, wordWrap='CJK'),
    'h1': ParagraphStyle('H1', fontName='ChineseBold', fontSize=13.5, leading=20, spaceBefore=9, spaceAfter=7, keepWithNext=True),
    'h2': ParagraphStyle('H2', fontName='ChineseBold', fontSize=10.8, leading=16, spaceBefore=7, spaceAfter=5, keepWithNext=True),
    'cell': ParagraphStyle('Cell', fontName='Chinese', fontSize=8.5, leading=12, wordWrap='CJK'),
    'caption': ParagraphStyle('Caption', fontName='Chinese', fontSize=8.5, leading=12, alignment=TA_CENTER, spaceAfter=9),
    'code': ParagraphStyle('Code', fontName='Chinese', fontSize=7.6, leading=11, spaceAfter=3, wordWrap='CJK'),
}

def paragraph(text, style='body'):
    return Paragraph(escape(text.replace('`', '')), styles[style])

story = []
lines = source.read_text(encoding='utf-8').splitlines()
i, code = 0, False
while i < len(lines):
    line = lines[i]
    if line.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].startswith('|'):
            values = [v.strip() for v in lines[i].strip('|').split('|')]
            if not all(re.match(r'^:?-+:?$', v) for v in values):
                rows.append([paragraph(v, 'cell') for v in values])
            i += 1
        widths = [47*mm, 123*mm] if len(rows[0]) == 2 else [64*mm, 53*mm, 53*mm]
        tab = Table(rows, colWidths=widths, repeatRows=1, hAlign='LEFT')
        tab.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#dce6f1')),
            ('GRID', (0,0), (-1,-1), .5, colors.HexColor('#d9d9d9')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TOPPADDING', (0,0), (-1,-1), 5), ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 7), ('RIGHTPADDING', (0,0), (-1,-1), 7),
        ]))
        story.extend([tab, Spacer(1, 8)])
        continue
    if line.startswith('```'):
        code = not code
    elif line == '<!-- pagebreak -->':
        story.append(PageBreak())
    elif line.startswith('# '):
        story.append(paragraph(line[2:], 'title'))
    elif line.startswith('## '):
        story.append(paragraph(line[3:], 'h1'))
    elif line.startswith('### '):
        story.append(paragraph(line[4:], 'h2'))
    elif line.startswith('!['):
        alt, relative = re.match(r'!\[(.*?)\]\((.*?)\)', line).groups()
        path = (source.parent / relative).resolve()
        width, height = PILImage.open(path).size
        display_width = 130*mm
        img = Image(str(path), width=display_width, height=display_width * height/width)
        story.append(KeepTogether([img, Spacer(1, 4)]))
    elif line.strip():
        story.append(paragraph(line, 'code' if code else 'caption' if line.startswith('图 ') else 'body'))
    i += 1

def footer(canvas, document):
    canvas.setFont('Chinese', 8)
    canvas.setFillColor(colors.HexColor('#666666'))
    canvas.drawCentredString(105*mm, 10*mm, str(document.page))

target = ROOT / 'docs/实验报告.pdf'
document = SimpleDocTemplate(str(target), pagesize=(210*mm, 297*mm),
                             leftMargin=20*mm, rightMargin=20*mm, topMargin=16*mm, bottomMargin=16*mm,
                             title='基于 YOLOv5 的道路车辆双向计数系统实验报告', author='')
document.build(story, onFirstPage=footer, onLaterPages=footer)
print(target)
