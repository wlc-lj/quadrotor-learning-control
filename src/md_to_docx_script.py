# -*- coding: utf-8 -*-
"""把 SCRIPT_EN.md 转成排版好的 Word 文档 (python-docx)。"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"D:\机器学习项目\drone_rl")
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "SCRIPT_EN.md"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "SCRIPT_EN.docx"

LATIN = "Times New Roman"
HEI = "黑体"
SONG = "宋体"


def set_run_fonts(run, latin=LATIN, east=SONG, size=None, bold=None, color=None):
    run.font.name = latin
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def style_fonts(style, latin, east, size, bold=None, color=(0, 0, 0)):
    style.font.name = latin
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    style.font.color.rgb = RGBColor(*color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), latin)
    rfonts.set(qn("w:eastAsia"), east)
    # 去掉主题字体/主题色引用
    for tag in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(tag)) is not None:
            del rfonts.attrib[qn(tag)]
    col = rpr.find(qn("w:color"))
    if col is not None:
        for tag in ("w:themeColor", "w:themeShade", "w:themeTint"):
            if col.get(qn(tag)) is not None:
                del col.attrib[qn(tag)]


def add_runs(par, text, size=12, bold_all=False, color=None, latin=LATIN, east=SONG,
             italic=False):
    """解析 **粗体** 与 `code` 行内标记"""
    tokens = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = par.add_run(tok[2:-2])
            set_run_fonts(r, latin, east, size, bold=True, color=color)
        elif tok.startswith("`") and tok.endswith("`"):
            r = par.add_run(tok[1:-1])
            set_run_fonts(r, "Consolas", east, size - 1, bold=bold_all, color=color)
        else:
            r = par.add_run(tok)
            set_run_fonts(r, latin, east, size, bold=bold_all, color=color)
        r.font.italic = italic


def no_indent(par, before=0, after=0, line=1.5):
    pf = par.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(0)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=110, right=110):
    tcpr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, v in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcpr.append(mar)


def row_cant_split(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trpr.append(el)


def row_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trpr.append(el)


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)
    set_run_fonts(run, LATIN, SONG, 10.5)
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)


def main():
    lines = SRC.read_text(encoding="utf-8").splitlines()

    doc = Document()

    # ---------- 页面 ----------
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)

    # ---------- 样式 ----------
    st = doc.styles
    normal = st["Normal"]
    style_fonts(normal, LATIN, SONG, 12)
    npf = normal.paragraph_format
    npf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    npf.space_before = Pt(0)
    npf.space_after = Pt(0)

    title = st["Title"]
    style_fonts(title, LATIN, HEI, 18, bold=True)
    title.font.italic = False
    tpf = title.paragraph_format
    tpf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tpf.space_before = Pt(0)
    tpf.space_after = Pt(18)
    # 去掉 Title 样式自带的下边框
    tp = title.element.find(qn("w:pPr"))
    if tp is not None:
        bdr = tp.find(qn("w:pBdr"))
        if bdr is not None:
            tp.remove(bdr)

    for nm, size, before, after in (("Heading 1", 16, 14, 6), ("Heading 2", 14, 11, 5)):
        h = st[nm]
        style_fonts(h, LATIN, HEI, size, bold=True)
        h.font.italic = False
        hpf = h.paragraph_format
        hpf.space_before = Pt(before)
        hpf.space_after = Pt(after)
        hpf.keep_with_next = True
        hpf.first_line_indent = Pt(0)
        hpf.line_spacing = 1.25
        # 去掉默认模板里的编号
        ppr = h.element.find(qn("w:pPr"))
        if ppr is not None:
            numpr = ppr.find(qn("w:numPr"))
            if numpr is not None:
                ppr.remove(numpr)

    add_page_number_footer(sec)

    # ---------- 解析并写入 ----------
    i = 0
    n = len(lines)
    first_h1_used_as_title = False

    while i < n:
        raw = lines[i]
        line = raw.rstrip()
        s = line.strip()

        if not s or s == "---":
            i += 1
            continue

        # 标题
        if s.startswith("# "):
            text = s[2:].strip()
            p = doc.add_paragraph(style="Title")
            add_runs(p, text, size=18, bold_all=True, latin=LATIN, east=HEI)
            first_h1_used_as_title = True
            i += 1
            continue

        if s.startswith("## "):
            text = s[3:].strip()
            p = doc.add_paragraph(style="Heading 1")
            add_runs(p, text, size=16, bold_all=True, latin=LATIN, east=HEI)
            i += 1
            continue

        # 引用块（演讲稿正文）
        if s.startswith(">"):
            block = []
            while i < n and lines[i].strip().startswith(">"):
                block.append(lines[i].strip()[1:].strip())
                i += 1
            # 按“以 ** 开头的行”切段，其余连续行合并为一段
            groups = []
            for bl in block:
                if not bl:
                    continue
                if bl.startswith("**") and groups:
                    groups.append([bl])
                elif bl.startswith("**"):
                    groups.append([bl])
                else:
                    if groups and not groups[-1][0].startswith("**"):
                        groups[-1].append(bl)
                    else:
                        groups.append([bl])
            for g in groups:
                text = " ".join(g)
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.left_indent = Cm(0.85)
                pf.first_line_indent = Pt(0)
                pf.space_before = Pt(4)
                pf.space_after = Pt(4)
                pf.line_spacing = 1.5
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_runs(p, text, size=12)
            continue

        # 表格
        if s.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            ncol = len(rows[0])
            table = doc.add_table(rows=len(rows), cols=ncol)
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = True
            widths = [Cm(2.6), Cm(4.6), Cm(8.8)] if ncol == 3 else [Cm(16.0 / ncol)] * ncol
            for ri, r in enumerate(rows):
                row = table.rows[ri]
                row_cant_split(row)
                if ri == 0:
                    row_header(row)
                for ci in range(ncol):
                    cell = row.cells[ci]
                    cell.vertical_alignment = 1  # center
                    set_cell_margins(cell)
                    txt = r[ci] if ci < len(r) else ""
                    cp = cell.paragraphs[0]
                    cp.paragraph_format.first_line_indent = Pt(0)
                    cp.paragraph_format.left_indent = Pt(0)
                    cp.paragraph_format.right_indent = Pt(0)
                    cp.paragraph_format.space_before = Pt(0)
                    cp.paragraph_format.space_after = Pt(0)
                    cp.paragraph_format.line_spacing = 1.15
                    if ri == 0 or ci == 0 or ci == 1:
                        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    else:
                        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    add_runs(cp, txt, size=10.5, bold_all=(ri == 0))
                    if ri == 0:
                        shade(cell, "D9D9D9")
            for ri in range(len(rows)):
                table.rows[ri].cells[0].width = widths[0]
                if ncol == 3:
                    table.rows[ri].cells[1].width = widths[1]
                    table.rows[ri].cells[2].width = widths[2]
            # 表后留一点空
            sp = doc.add_paragraph()
            no_indent(sp, 0, 0, 1.0)
            sp.paragraph_format.space_after = Pt(2)
            for r in sp.runs:
                r.font.size = Pt(6)
            continue

        # 普通段落（含 ** 开头的提示行 / 问答）
        # 先判断是否属于“粗体整行提问”形式: **Q1. ...**
        if s.startswith("**") and s.endswith("**") and s.count("**") == 2:
            text = s[2:-2]
            if re.match(r"^Q\d+\.", text):
                p = doc.add_paragraph(style="Heading 2")
                add_runs(p, text, size=14, bold_all=True, latin=LATIN, east=HEI)
            else:
                p = doc.add_paragraph()
                no_indent(p, 6, 2, 1.5)
                p.paragraph_format.keep_with_next = True
                add_runs(p, text, size=12, bold_all=True)
            i += 1
            continue

        # 元信息行 **Deck:** ...
        if s.startswith("**Deck:**") or s.startswith("**Total:**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            no_indent(p, 0, 2, 1.25)
            add_runs(p, s, size=11.5)
            i += 1
            continue

        # 提示行（Eye contact / Key numbers / Gesture ...）
        if s.startswith("**"):
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.85)
            pf.first_line_indent = Pt(0)
            pf.space_before = Pt(2)
            pf.space_after = Pt(10)
            pf.line_spacing = 1.25
            add_runs(p, s, size=11, color=(0x44, 0x44, 0x44))
            i += 1
            continue

        # 普通正文（问答的回答、前言句等）
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.first_line_indent = Cm(0.85)
        pf.space_before = Pt(2)
        pf.space_after = Pt(8)
        pf.line_spacing = 1.5
        add_runs(p, s, size=12)
        i += 1

    doc.save(str(OUT))
    print("saved", OUT)


if __name__ == "__main__":
    main()