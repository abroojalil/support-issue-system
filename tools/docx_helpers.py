"""Small helpers for writing tidy Word documents with python-docx."""
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(0x1F, 0x3A, 0x5F)


def new_document(title, subtitle, landscape=False):
    document = Document()
    document.core_properties.author = "Abroo Jalil"
    document.core_properties.title = title
    section = document.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)  # A4
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = section.page_height, section.page_width
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Inches(0.7))
    normal = document.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    for name, size in (("Title", 22), ("Heading 1", 15), ("Heading 2", 12.5), ("Heading 3", 11)):
        style = document.styles[name]
        style.font.name, style.font.size, style.font.color.rgb = "Calibri", Pt(size), NAVY
    add_page_number(section)
    document.add_heading(title, level=0)
    document.add_paragraph(subtitle)
    return document


def add_page_number(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def shade(cell, colour):
    fill = OxmlElement("w:shd")
    fill.set(qn("w:val"), "clear")
    fill.set(qn("w:fill"), colour)
    cell._tc.get_or_add_tcPr().append(fill)


def column_widths(headers, rows, total, font_size):
    """Give each column room for its longest word, then share the rest by text length."""
    smallest, extra = [], []
    for index, header in enumerate(headers):
        longest = 0
        longest_word = 0
        for value in [header] + [row[index] for row in rows]:
            longest = max(longest, len(str(value)))
            for part in str(value).split():
                longest_word = max(longest_word, len(part))
        # about 0.6 of the font size per letter, plus the cell padding
        smallest.append(int(Pt(longest_word * font_size * 0.6)) + Inches(0.17))
        extra.append(min(longest, 90))
    spare = max(total - sum(smallest), 0)
    widths = []
    for low, weight in zip(smallest, extra):
        widths.append(low + int(spare * weight / sum(extra)))
    return widths


def add_table(document, headers, rows, font_size=9):
    section = document.sections[-1]
    total = section.page_width - section.left_margin - section.right_margin
    widths = column_widths(headers, rows, total, font_size)
    table = document.add_table(rows=1, cols=len(headers), style="Table Grid")
    table.autofit = False
    for number, values in enumerate([headers] + rows):
        cells = table.rows[0].cells if number == 0 else table.add_row().cells
        for cell, value, width in zip(cells, values, widths):
            cell.width = width
            cell.text = str(value)
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
            run = cell.paragraphs[0].runs[0]
            run.font.size = Pt(font_size)
            if number == 0:
                run.bold = True
                shade(cell, "D9E2F3")
    header_mark = OxmlElement("w:tblHeader")  # repeat the header on each page
    table.rows[0]._tr.get_or_add_trPr().append(header_mark)
    for column, width in zip(table.columns, widths):
        column.width = width
    document.add_paragraph()


def add_code(document, text, size=8):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(text.rstrip("\n"))
    run.font.name, run.font.size = "Consolas", Pt(size)


def add_markdown(document, text):
    """Handle the few markdown features used in docs/implementation.md."""
    blocks, current, in_code = [], [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            if in_code:
                blocks.append(("code", current))
            elif current:
                blocks.append(("text", current))
            current, in_code = [], not in_code
        elif not line.strip() and not in_code:
            if current:
                blocks.append(("text", current))
            current = []
        else:
            current.append(line)
    if current:
        blocks.append(("text", current))
    for kind, lines in blocks:
        if kind == "code":
            add_code(document, "\n".join(lines))
        else:
            add_block(document, lines)


def add_block(document, lines):
    first = lines[0]
    if first.startswith("#"):
        level = len(first) - len(first.lstrip("#"))
        if level > 1:
            document.add_heading(first.lstrip("# "), level=level - 1)
        if lines[1:]:
            add_block(document, lines[1:])
    elif first.startswith("|"):
        rows = []
        for line in lines:
            if not set(line) <= set("|-: "):
                rows.append([cell.strip().replace("`", "")
                             for cell in line.strip().strip("|").split("|")])
        add_table(document, rows[0], rows[1:])
    elif first.startswith("- ") or first[:3] in ("1. ",):
        items = []
        for line in lines:
            if line.startswith("- ") or line.split(". ")[0].isdigit():
                items.append(line.split(" ", 1)[1])
            else:
                items[-1] += " " + line.strip()
        for number, item in enumerate(items, start=1):
            item = item.replace("`", "")
            if first.startswith("- "):
                document.add_paragraph(item, style="List Bullet")
            else:  # typed numbers, so every list starts again at 1
                paragraph = document.add_paragraph(f"{number}. {item}")
                paragraph.paragraph_format.left_indent = Inches(0.25)
    else:
        document.add_paragraph(" ".join(lines).replace("`", ""))
