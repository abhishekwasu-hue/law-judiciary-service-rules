"""GR draft in the standard Maharashtra GR layout (model: Industries Dept GR खरेदी-2026/प्र.क्र.204/उद्योग-4,
dt. 22.07.2026, pdf/gr/202607221236148852.pdf): subject top-right, centred heading block, वाचा, प्रस्तावना,
शासन निर्णय with numbered sub-heads and table, website/संकेतांक line, Governor line, signer, प्रति list,
header "शासन निर्णय क्रमांकः ..." from page 2, footer "पृष्ठ X पैकी Y". Content = tools/spec.json "order".
usage: python3 build_gr_format.py spec.json out.docx"""
import json, re, sys
import docx
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH as WA
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

F = 'DVOT-SurekhMR'
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
dv = lambda s: s.translate(DEV)
spec = json.load(open(sys.argv[1], encoding='utf-8'))['order']
REF = dv(spec['ref_no'])

d = docx.Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin, sec.right_margin, sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.0), Cm(1.8), Cm(1.8)
st = d.styles['Normal']; st.font.name = F; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:cs'), F); st.element.rPr.rFonts.set(qn('w:eastAsia'), F)
st.paragraph_format.space_after = Pt(0)


def run(p, txt, bold=False, underline=False, size=12):
    r = p.add_run(txt); r.bold = bold; r.underline = underline; r.font.size = Pt(size)
    rp = r._element.get_or_add_rPr(); rf = rp.get_or_add_rFonts()
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), F)
    e = OxmlElement('w:szCs'); e.set(qn('w:val'), str(size * 2)); rp.append(e)
    if bold: rp.append(OxmlElement('w:bCs'))
    return r


def para(txt='', align=WA.JUSTIFY, bold=False, underline=False, first=None, left=None, hanging=None,
         before=0, after=2, line=1.15, container=None):
    p = (container or d).add_paragraph(); p.alignment = align
    pf = p.paragraph_format; pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = line
    if first is not None: pf.first_line_indent = Cm(first)
    if left is not None: pf.left_indent = Cm(left)
    if hanging is not None: pf.left_indent = Cm(hanging[0]); pf.first_line_indent = Cm(-hanging[1])
    if txt: run(p, txt, bold, underline)
    return p


def labelled(label, txt, **kw):
    p = para(**kw); run(p, label, bold=True, underline=True); run(p, ' ' + txt if txt else ''); return p


# subject, top right
para(dv(spec['subject']), align=WA.JUSTIFY, bold=True, left=8.0, after=14)
# heading block
for i, t in enumerate(['महाराष्ट्र शासन', 'विधि व न्याय विभाग', 'शासन निर्णय क्र. : ' + REF,
                       'मादाम कामा मार्ग, हुतात्मा राजगुरु चौक,', 'मंत्रालय, मुंबई ४०० ०३२.',
                       'दिनांक : ' + dv(spec['date']) + '.']):
    para(t, align=WA.CENTER, bold=True, after=0)
para(after=6)
# वाचा
reads = spec.get('read', [])
p = para(hanging=(2.8, 1.6), after=4); run(p, 'वाचा:-', bold=True, underline=True)
run(p, '\t' + '१) ' + dv(reads[0]))
pf = p.paragraph_format; pf.tab_stops.add_tab_stop(Cm(2.8))
for k, r_ in enumerate(reads[1:], 2):
    para(dv(f'{k}) ') + dv(r_), hanging=(2.8, 0.6), after=4)
# प्रस्तावना
para('प्रस्तावना :-', align=WA.LEFT, bold=True, underline=True, before=6, after=2)
for k, t in enumerate(spec.get('preamble', [])):
    if k == 0:
        para(dv(t), first=1.25)
    else:
        p = para(hanging=(1.25, 1.25)); run(p, dv(f'{k + 1}.') + '\t' + dv(t))
# शासन निर्णय
para('शासन निर्णय :-', align=WA.LEFT, bold=True, underline=True, before=8, after=2)
ops = spec['operative']
para(dv(ops[0]), first=1.25)
n = 2  # paragraph numbers after the sub-heads
sub_no = 0
for item in ops[1:]:
    if isinstance(item, dict) and 'table' in item:
        sub_no += 1
        p = para(left=0.6, before=4, after=4); run(p, dv(f'{sub_no})') + '\t', bold=True); run(p, 'समितीची रचना :', bold=True); p.paragraph_format.keep_with_next = True
        rows = item['table']
        t = d.add_table(rows=0, cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = 'Table Grid'
        W = [Cm(1.4), Cm(10.0), Cm(4.0)]
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for ci, txt in enumerate(row):
                c = cells[ci]; c.width = W[ci]; c.vertical_alignment = VA.CENTER
                cp = c.paragraphs[0]; cp.alignment = WA.CENTER if (ri == 0 or ci != 1) else WA.LEFT
                cp.paragraph_format.space_after = Pt(1); cp.paragraph_format.space_before = Pt(1)
                run(cp, dv(txt), bold=(ri == 0))
                if ri < len(rows) - 1: cp.paragraph_format.keep_with_next = True
        t.autofit = False
        for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), W): gc.set(qn('w:w'), str(int(w.twips)))
        tl = OxmlElement('w:tblLayout'); tl.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(tl)
    elif isinstance(item, dict) and 'sub' in item:
        for s in item['sub']:
            m = re.match(r'^(\([^)]+\))\s*(.*)$', s)
            p = para(hanging=(2.6, 0.8), after=2); run(p, m.group(1) + '\t' + dv(m.group(2)))
            p.paragraph_format.tab_stops.add_tab_stop(Cm(2.6))
    elif isinstance(item, str) and item.startswith('सदर समितीची कार्यकक्षा'):
        sub_no += 1
        p = para(left=0.6, before=6, after=4); run(p, dv(f'{sub_no})') + '\t', bold=True); run(p, 'समितीची कार्यकक्षा :', bold=True); p.paragraph_format.keep_with_next = True
    else:
        n = max(n, sub_no + 1)
        p = para(hanging=(1.25, 1.25), before=4); run(p, dv(f'{n}.') + '\t' + dv(item)); n += 1
if spec.get('website_line', True):
    n = max(n, sub_no + 1)
    p = para(hanging=(1.25, 1.25), before=4)
    run(p, dv(f'{n}.') + '\tसदर शासन निर्णय महाराष्ट्र शासनाच्या ')
    run(p, 'www.maharashtra.gov.in', underline=True)
    run(p, ' या संकेतस्थळावर उपलब्ध करण्यात आला असून त्याचा संकेतांक ____ असा आहे. हा आदेश डिजीटल स्वाक्षरीने साक्षांकित करुन काढण्यात येत आहे.')
para('महाराष्ट्राचे राज्यपाल यांच्या आदेशानुसार व नावाने,', align=WA.LEFT, first=1.25, before=8, after=24)
sg = spec.get('signer', {})
para(sg.get('name', '( ____ )'), align=WA.CENTER, bold=True, left=7.0, after=0)
para(sg.get('designation', 'अवर सचिव, महाराष्ट्र शासन'), align=WA.CENTER, bold=True, left=7.0, after=8)
para('प्रति,', align=WA.LEFT, bold=True, after=2)
for k, c in enumerate(spec.get('copies', []), 1):
    p = para(hanging=(1.6, 0.8), after=1); run(p, dv(f'{k}.') + '\t' + dv(c) + ('' if c.endswith('.') else '.'))

# header from page 2, footer page X of Y
sec.different_first_page_header_footer = True


def field(p, code):
    r = run(p, '')
    for tag, attr in (('w:fldChar', 'begin'), ('w:instrText', None), ('w:fldChar', 'separate')):
        e = OxmlElement(tag)
        if attr: e.set(qn('w:fldCharType'), attr)
        else: e.set(qn('xml:space'), 'preserve'); e.text = code
        r._element.append(e)
    r2 = run(p, '1'); e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), 'end'); r2._element.append(e)


hp = sec.header.paragraphs[0]; hp.alignment = WA.LEFT
run(hp, 'शासन निर्णय क्रमांकः '); run(hp, REF, bold=True)
pPr = hp._p.get_or_add_pPr(); bdr = OxmlElement('w:pBdr'); b = OxmlElement('w:bottom')
for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:space', '1'), ('w:color', '000000')): b.set(qn(k), v)
bdr.append(b); pPr.append(bdr)
for ft in (sec.footer, sec.first_page_footer):
    fp = ft.paragraphs[0]; fp.alignment = WA.RIGHT
    run(fp, 'पृष्ठ '); field(fp, 'PAGE'); run(fp, ' पैकी '); field(fp, 'NUMPAGES')
d.core_properties.author = ''
d.save(sys.argv[2])
print('ok', sys.argv[2])
