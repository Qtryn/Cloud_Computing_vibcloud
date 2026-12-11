"""Build the academic Word report from FINAL_REPORT.md and its figures."""

from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent


def set_font(style, size):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    fonts = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    if fonts is not None:
        for name in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            fonts.attrib.pop(qn(f"w:{name}"), None)


def field(paragraph, instruction):
    node = OxmlElement("w:fldSimple")
    node.set(qn("w:instr"), instruction)
    paragraph._p.append(node)


def plain(value):
    return value.replace("`", "").replace("**", "")


def bookmark(paragraph, index):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(index))
    start.set(qn("w:name"), f"section_{index}")
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(index))
    paragraph._p.append(start)
    paragraph._p.append(end)


def contents_link(paragraph, text, index):
    link = OxmlElement("w:hyperlink")
    link.set(qn("w:anchor"), f"section_{index}")
    run = OxmlElement("w:r")
    label = OxmlElement("w:t")
    label.text = text
    run.append(label)
    link.append(run)
    paragraph._p.append(link)


def add_table(document, rows):
    table = document.add_table(rows=0, cols=len(rows[0]))
    table.style = "Table Grid"
    for index, values in enumerate(rows):
        row = table.add_row()
        if index == 0:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell, value in zip(row.cells, values):
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(3)
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.line_spacing = 1.03
            paragraph.paragraph_format.keep_with_next = index == 0
            run = paragraph.add_run(plain(value))
            run.font.size = Pt(10.5)
            run.bold = index == 0
            if index == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "E8EEF3")
                cell._tc.get_or_add_tcPr().append(shade)
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def main():
    document = Document()
    document.core_properties.title = "VibCloud: Cloud-Native Machinery Vibration Monitoring with TinyML and Event-Driven Autoscaling"
    document.core_properties.author = "VibCloud project team"
    section = document.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = section.left_margin = section.right_margin = Inches(1)
    document.styles["Normal"].paragraph_format.line_spacing = 1.1
    document.styles["Normal"].paragraph_format.space_after = Pt(6)
    for name, size in {"Normal": 12, "Title": 19, "Heading 1": 15, "Heading 2": 13, "Caption": 11,
                       "Footer": 10, "List Bullet": 12, "TOC 1": 12}.items():
        if name in document.styles:
            set_font(document.styles[name], size)
    for border in document.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(footer, "PAGE")

    blocks = (ROOT / "FINAL_REPORT.md").read_text(encoding="utf-8").strip().split("\n\n")
    chapters = [block[3:] for block in blocks if block.startswith("## ")]
    chapter_index = 0
    for block in blocks:
        if block == "<!-- page -->":
            document.add_page_break()
        elif block == "<!-- toc -->":
            document.add_paragraph("Contents", style="Title")
            for index, chapter in enumerate(chapters, start=1):
                contents_link(document.add_paragraph(), chapter, index)
        elif block.startswith("## "):
            chapter_index += 1
            bookmark(document.add_heading(block[3:], level=1), chapter_index)
        elif block.startswith("### "):
            document.add_heading(block[4:], level=2)
        elif block.startswith("# "):
            document.add_paragraph(block[2:], style="Title")
        elif block.startswith("!["):
            match = re.fullmatch(r"!\[(.+)\]\((.+)\)", block)
            document.add_picture(str(ROOT / match.group(2)), width=Inches(6.25))
            document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            document.paragraphs[-1].paragraph_format.keep_with_next = True
            document.paragraphs[-1].runs[0]._r.xpath(".//wp:docPr")[0].set("descr", match.group(1))
        elif block.startswith("|"):
            rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in block.splitlines()]
            add_table(document, rows[:1] + rows[2:])
        elif block.startswith(("Figure ", "Table ")):
            caption = document.add_paragraph(plain(block), style="Caption")
            caption.paragraph_format.keep_with_next = block.startswith("Table ")
        elif block.startswith("- "):
            for line in block.splitlines():
                document.add_paragraph(plain(line[2:]), style="List Bullet")
        else:
            document.add_paragraph(plain(block.replace("\n", " ")))
    document.save(ROOT / "FINAL_REPORT.docx")


if __name__ == "__main__":
    main()
