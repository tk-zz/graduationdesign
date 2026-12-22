from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

doc = Document("work/shenbao.docx")

def iter_block_items(parent):
    from docx.oxml.ns import qn
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)

ti = 0
for block in iter_block_items(doc):
    if isinstance(block, Paragraph):
        t = block.text.strip()
        if t:
            print(f"[P style={block.style.name}] {t}")
    else:
        ti += 1
        print(f"===== TABLE {ti} rows={len(block.rows)} cols={len(block.columns)} =====")
        for ri, row in enumerate(block.rows):
            cells = []
            seen = set()
            for ci, cell in enumerate(row.cells):
                if id(cell._tc) in seen:
                    continue
                seen.add(id(cell._tc))
                txt = cell.text.replace("\n", " ⏎ ").strip()
                cells.append(f"({ri},{ci}) {txt}")
            print(" | ".join(cells))
        print("===== END TABLE =====")
