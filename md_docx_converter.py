#!/usr/bin/env python3
"""
Conversor bidireccional Markdown ↔ DOCX
Uso:
  python md_docx_converter.py md2docx entrada.md [salida.docx]
  python md_docx_converter.py docx2md entrada.docx [salida.md]
"""

import sys
import os
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn


# ============================================================
# ESTILOS COMPARTIDOS
# ============================================================

def setup_document_styles(doc: Document):
    """Configura estilos base en el documento DOCX."""
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = 1.15

    for level in range(1, 4):
        hs = doc.styles[f'Heading {level}']
        hs.font.name = 'Calibri'
        hs.font.color.rgb = RGBColor(0x1A, 0x3C, 0x5E)
        hs.font.bold = True
        if level == 1:
            hs.font.size = Pt(20)
            hs.paragraph_format.space_before = Pt(24)
            hs.paragraph_format.space_after = Pt(12)
        elif level == 2:
            hs.font.size = Pt(16)
            hs.paragraph_format.space_before = Pt(18)
            hs.paragraph_format.space_after = Pt(8)
        else:
            hs.font.size = Pt(13)
            hs.paragraph_format.space_before = Pt(12)
            hs.paragraph_format.space_after = Pt(6)

    # Estilo para bloques de código
    if 'Code Block' not in doc.styles:
        cs = doc.styles.add_style('Code Block', WD_STYLE_TYPE.PARAGRAPH)
        cs.font.name = 'Consolas'
        cs.font.size = Pt(9.5)
        cs.font.color.rgb = RGBColor(0x2D, 0x2D, 0x2D)
        cs.paragraph_format.space_after = Pt(4)
        cs.paragraph_format.space_before = Pt(4)
        cs.paragraph_format.left_indent = Inches(0.3)
        cs.paragraph_format.right_indent = Inches(0.3)

    # Lista con sangría personalizada
    if 'Custom List' not in doc.styles:
        ls = doc.styles.add_style('Custom List', WD_STYLE_TYPE.PARAGRAPH)
        ls.font.name = 'Calibri'
        ls.font.size = Pt(11)
        ls.paragraph_format.space_after = Pt(3)
        ls.paragraph_format.left_indent = Inches(0.5)


# ============================================================
# MARKDOWN → DOCX
# ============================================================

class MarkdownToDocx:
    def __init__(self):
        self.doc = Document()
        setup_document_styles(self.doc)
        self.in_code_block = False
        self.code_buffer = []
        self.code_lang = ''
        self.list_stack = []

    def convert(self, md_path: str, docx_path: str = None):
        md_path = Path(md_path)
        if not md_path.exists():
            raise FileNotFoundError(f"No existe: {md_path}")

        if docx_path is None:
            docx_path = md_path.with_suffix('.docx')

        text = md_path.read_text(encoding='utf-8')
        lines = text.split('\n')

        i = 0
        while i < len(lines):
            line = lines[i]
            self.process_line(line, lines, i)
            i += 1

        if self.in_code_block:
            self.flush_code_block()

        self.doc.save(docx_path)
        print(f"[OK] DOCX guardado en: {docx_path}")

    def process_line(self, line, all_lines, idx):
        stripped = line.rstrip()
        raw = line

        # --- Bloques de código ---
        if stripped.startswith('```'):
            if not self.in_code_block:
                self.in_code_block = True
                self.code_lang = stripped[3:].strip()
                self.code_buffer = []
            else:
                self.flush_code_block()
                self.in_code_block = False
                self.code_buffer = []
                self.code_lang = ''
            return

        if self.in_code_block:
            self.code_buffer.append(line)
            return

        # --- Encabezados ---
        m = re.match(r'^(#{1,6})\s+(.*)', stripped)
        if m:
            level = min(len(m.group(1)), 3)
            self.doc.add_heading(m.group(2).strip(), level=level)
            return

        # --- Línea horizontal ---
        if re.match(r'^[-*_]{3,}$', stripped):
            p = self.doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(12)
            pPr = p._p.get_or_add_pPr()
            pBdr = pPr.makeelement(qn('w:pBdr'), {})
            bottom = pBdr.makeelement(qn('w:bottom'), {
                qn('w:val'): 'single',
                qn('w:sz'): '6',
                qn('w:space'): '1',
                qn('w:color'): '1A3C5E'
            })
            pBdr.append(bottom)
            pPr.append(pBdr)
            return

        # --- Tablas (formato pipe) ---
        if '|' in stripped and stripped.count('|') >= 2:
            table_lines = []
            j = idx
            while j < len(all_lines) and '|' in all_lines[j] and all_lines[j].count('|') >= 2:
                table_lines.append(all_lines[j].strip())
                j += 1
            if len(table_lines) >= 2:
                self.parse_table(table_lines)
                return

        # --- Listas ---
        m = re.match(r'^(\s*)([-*+])\s+(.*)', line)
        if m:
            indent = len(m.group(1))
            content = m.group(3)
            level = indent // 2
            self.add_list_item(content, level, bullet=True)
            return

        m = re.match(r'^(\s*)(\d+)\.\s+(.*)', line)
        if m:
            indent = len(m.group(1))
            content = m.group(3)
            level = indent // 2
            self.add_list_item(content, level, bullet=False)
            return

        # --- Párrafo normal ---
        if stripped:
            p = self.doc.add_paragraph()
            self.add_formatted_text(p, stripped)
        else:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)

    def flush_code_block(self):
        if self.code_buffer:
            code_text = '\n'.join(self.code_buffer).rstrip()
            p = self.doc.add_paragraph(code_text, style='Code Block')
            if self.code_lang:
                pass

    def parse_table(self, lines):
        rows = []
        for line in lines:
            parts = [c.strip() for c in line.strip('|').split('|')]
            rows.append(parts)

        if not rows:
            return

        header_row = rows[0]
        data_rows = []
        for r in rows[1:]:
            if all(re.match(r'^[-:]+$', c) for c in r):
                continue
            data_rows.append(r)

        table = self.doc.add_table(rows=1 + len(data_rows), cols=len(header_row))
        table.style = 'Light Grid Accent 1'

        for i, cell_text in enumerate(header_row):
            cell = table.rows[0].cells[i]
            cell.text = cell_text
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)

        for r_idx, row_data in enumerate(data_rows):
            for c_idx, cell_text in enumerate(row_data):
                if c_idx < len(table.columns):
                    cell = table.rows[r_idx + 1].cells[c_idx]
                    cell.text = cell_text
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(10)

        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)

    def add_list_item(self, text, level, bullet=True):
        if level == 0:
            style = 'List Bullet' if bullet else 'List Number'
        else:
            style = 'Custom List'
        p = self.doc.add_paragraph(style=style)
        p.paragraph_format.left_indent = Inches(0.5 + level * 0.3)
        self.add_formatted_text(p, text)

    def add_formatted_text(self, paragraph, text):
        parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\[.*?\]\(.*?\))', text)
        for part in parts:
            if not part:
                continue
            if part.startswith('**') and part.endswith('**'):
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            elif part.startswith('*') and part.endswith('*') and not part.startswith('**'):
                run = paragraph.add_run(part[1:-1])
                run.italic = True
            elif part.startswith('`') and part.endswith('`'):
                run = paragraph.add_run(part[1:-1])
                run.font.name = 'Consolas'
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(0x2D, 0x2D, 0x2D)
            elif part.startswith('[') and '](' in part and part.endswith(')'):
                match = re.match(r'\[(.*?)\]\((.*?)\)', part)
                if match:
                    run = paragraph.add_run(match.group(1))
                    run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x5E)
                    run.underline = True
            else:
                paragraph.add_run(part)


# ============================================================
# DOCX → MARKDOWN
# ============================================================

class DocxToMarkdown:
    def __init__(self):
        self.lines = []
        self.in_code_block = False
        self.list_level = 0

    def convert(self, docx_path: str, md_path: str = None):
        docx_path = Path(docx_path)
        if not docx_path.exists():
            raise FileNotFoundError(f"No existe: {docx_path}")

        if md_path is None:
            md_path = docx_path.with_suffix('.md')
        else:
            md_path = Path(md_path)

        doc = Document(docx_path)
        self.process_document(doc)

        md_path.write_text('\n'.join(self.lines), encoding='utf-8')
        print(f"[OK] Markdown guardado en: {md_path}")

    def process_document(self, doc: Document):
        for block in doc.element.body:
            tag = block.tag.split('}')[-1]
            if tag == 'p':
                self.process_paragraph(block)
            elif tag == 'tbl':
                self.process_table(block)

    def process_paragraph(self, p_elem):
        style = p_elem.find(qn('w:pStyle'))
        style_name = style.get(qn('w:val')) if style is not None else ''

        if style_name.startswith('Heading'):
            level = int(style_name[-1]) if style_name[-1].isdigit() else 1
            text = self.extract_text(p_elem)
            if text.strip():
                self.lines.append(f"{'#' * level} {text.strip()}")
                self.lines.append('')
            return

        if style_name == 'Code Block':
            text = self.extract_text(p_elem)
            if text.strip():
                self.lines.append('```')
                self.lines.append(text.rstrip())
                self.lines.append('```')
                self.lines.append('')
            return

        if style_name in ('List Bullet', 'List Number'):
            text = self.extract_formatted_text(p_elem)
            if text.strip():
                prefix = '- ' if 'Bullet' in style_name else '1. '
                self.lines.append(f"{prefix}{text.strip()}")
            return

        if style_name == 'Custom List':
            text = self.extract_formatted_text(p_elem)
            if text.strip():
                self.lines.append(f"  - {text.strip()}")
            return

        text = self.extract_formatted_text(p_elem)
        if text.strip():
            self.lines.append(text.strip())
            self.lines.append('')

    def extract_text(self, p_elem):
        texts = []
        for t in p_elem.iter(qn('w:t')):
            if t.text:
                texts.append(t.text)
        return ''.join(texts)

    def extract_formatted_text(self, p_elem):
        runs = p_elem.findall(qn('w:r'))
        parts = []
        for run in runs:
            rPr = run.find(qn('w:rPr'))
            bold = rPr is not None and rPr.find(qn('w:b')) is not None
            italic = rPr is not None and rPr.find(qn('w:i')) is not None
            underline = rPr is not None and rPr.find(qn('w:u')) is not None
            font = rPr.find(qn('w:rFonts')) if rPr is not None else None
            is_mono = font is not None and 'Consolas' in (font.get(qn('w:ascii')) or '')

            text = ''
            for t in run.iter(qn('w:t')):
                if t.text:
                    text += t.text

            if not text:
                continue

            if is_mono:
                parts.append(f"`{text}`")
            elif bold and italic:
                parts.append(f"***{text}***")
            elif bold:
                parts.append(f"**{text}**")
            elif italic:
                parts.append(f"*{text}*")
            elif underline:
                parts.append(f"__{text}__")
            else:
                parts.append(text)
        return ''.join(parts)

    def process_table(self, tbl_elem):
        rows = tbl_elem.findall(qn('w:tr'))
        if not rows:
            return

        md_rows = []
        for r_idx, row in enumerate(rows):
            cells = row.findall(qn('w:tc'))
            cell_texts = []
            for cell in cells:
                cell_parts = []
                for p in cell.iter(qn('w:p')):
                    cell_parts.append(self.extract_text(p))
                cell_texts.append(' '.join(cell_parts).replace('|', '\\|').strip())
            md_rows.append(cell_texts)

        if not md_rows:
            return

        col_count = max(len(r) for r in md_rows)
        norm_rows = [r + [''] * (col_count - len(r)) for r in md_rows]

        header = norm_rows[0]
        separator = ['---'] * col_count
        data = norm_rows[1:]

        self.lines.append('| ' + ' | '.join(header) + ' |')
        self.lines.append('| ' + ' | '.join(separator) + ' |')
        for row in data:
            self.lines.append('| ' + ' | '.join(row) + ' |')
        self.lines.append('')


# ============================================================
# CLI
# ============================================================

def get_input_path():
    while True:
        path = input("\nRuta del archivo a convertir ( .md o .docx ): ").strip().strip('"\'')
        if not path:
            print("  -> Ruta vacia. Intenta de nuevo.")
            continue
        p = Path(path)
        if not p.exists():
            print(f"  -> No existe: {p}")
            continue
        suffix = p.suffix.lower()
        if suffix not in ('.md', '.docx'):
            print(f"  -> Extension no soportada: {suffix}. Usa .md o .docx")
            continue
        return p

def main():
    if len(sys.argv) == 1:
        print("\n=== Conversor Markdown <-> DOCX ===")
        print("El archivo de salida se creara en la misma carpeta que el original.\n")

        input_path = get_input_path()
        suffix = input_path.suffix.lower()

        if suffix == '.md':
            mode = 'md2docx'
            output_path = input_path.with_suffix('.docx')
        else:
            mode = 'docx2md'
            output_path = input_path.with_suffix('.md')

        print(f"\nModo detectado: {mode}")
        print(f"Entrada : {input_path}")
        print(f"Salida  : {output_path}")

        confirm = input("\nContinuar? [S/n]: ").strip().lower()
        if confirm in ('n', 'no'):
            print("Cancelado.")
            return
    else:
        if len(sys.argv) < 3:
            print(__doc__)
            sys.exit(1)
        mode = sys.argv[1]
        input_path = Path(sys.argv[2])
        output_path = Path(sys.argv[3]) if len(sys.argv) > 3 else None

        if output_path is None:
            if mode == 'md2docx':
                output_path = input_path.with_suffix('.docx')
            else:
                output_path = input_path.with_suffix('.md')

    try:
        if mode == 'md2docx':
            converter = MarkdownToDocx()
            converter.convert(input_path, output_path)
        elif mode == 'docx2md':
            converter = DocxToMarkdown()
            converter.convert(input_path, output_path)
        else:
            print(f"Modo desconocido: {mode}")
            print("Use: md2docx o docx2md")
            sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()