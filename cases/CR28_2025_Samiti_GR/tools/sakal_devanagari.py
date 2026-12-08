"""Post-process a .docx: every run (body, tables, headers, footers) -> Sakal Marathi on all four rFonts,
all ASCII digits -> Devanagari (URLs left alone), curly double/single quotes -> straight (Sakal renders curly oddly).
usage: python3 sakal_devanagari.py in.docx out.docx"""
import sys, re, docx
from docx.oxml.ns import qn
SK = 'Sakal Marathi'; DEV = str.maketrans('0123456789', '०१२३४५६७८९')
QT = str.maketrans({'“': '"', '”': '"', '‘': "'", '’': "'"})
d = docx.Document(sys.argv[1])
parts = [d.element.body] + [h._element for s in d.sections for h in
         (s.header, s.footer, s.first_page_header, s.first_page_footer, s.even_page_header, s.even_page_footer)]
for root in parts:
    for r in root.iter(qn('w:r')):
        rp = r.find(qn('w:rPr'))
        if rp is None: rp = r.makeelement(qn('w:rPr'), {}); r.insert(0, rp)
        rf = rp.find(qn('w:rFonts'))
        if rf is None: rf = rp.makeelement(qn('w:rFonts'), {}); rp.insert(0, rf)
        for a in list(rf.attrib):
            if 'Theme' in a or 'hint' in a: del rf.attrib[a]
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), SK)
        for t in r.findall(qn('w:t')):
            if t.text and 'www.' not in t.text and '@' not in t.text:
                t.text = t.text.translate(DEV).translate(QT)
for st in d.styles:
    try:
        rf = st.element.rPr.rFonts if st.element.rPr is not None else None
        if rf is not None:
            for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), SK)
    except Exception: pass
d.save(sys.argv[2])
