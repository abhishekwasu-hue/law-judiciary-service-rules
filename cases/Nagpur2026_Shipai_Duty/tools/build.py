import copy, sys, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH as WA
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
SRC, OUT = sys.argv[1], sys.argv[2]
d = docx.Document(SRC); body = d.element.body; E = list(body)
F = 'DVOT-SurekhMR'
def settext(p, txt):
    rs = p.findall(qn('w:r')); keep = copy.deepcopy(rs[0].find(qn('w:rPr'))) if rs and rs[0].find(qn('w:rPr')) is not None else None
    for ch in list(p):
        if ch.tag != qn('w:pPr'): p.remove(ch)
    r = OxmlElement('w:r')
    if keep is not None: r.append(keep)
    t = OxmlElement('w:t'); t.text = txt; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve'); r.append(t); p.append(r)
settext(E[0], 'नागपूर येथील हिवाळी अधिवेशन-2026 करिता शिपाई / चतुर्थ श्रेणी कर्मचारी यांची ड्युटी लावण्याबाबत...')
settext(E[4], 'कार्यालयीन आदेश क्रमांक-विमंअ-2026/प्र.क्र.01/शिकाना')
settext(E[6], 'दिनांक:-___ डिसेंबर, 2026.')
settext(E[8], 'कार्यालयीन आदेश:-')
settext(E[10], '\tमहाराष्ट्र विधानमंडळाचे हिवाळी अधिवेशन-2026 नागपूर येथे दिनांक 07/12/2026 पासून सुरु होत आहे. सदर अधिवेशनाच्या कामकाजाकरीता विधि व न्याय विभागाच्या कार्यालयीन आदेश क्रमांक इएसटी-2026/प्र.क्र.49/का.2 अन्वये नियुक्त करण्यात आलेल्या खालील शिपाई / चतुर्थ श्रेणी कर्मचारी यांची बॅरेक क्रमांक 7 व बॅरेक क्रमांक 10, विधानभवन परिसर, नागपूर, ब शाखा, मा. प्रधान सचिव व विधि परामर्शी यांचे कार्यालय तसेच मा. सचिव (विधि विधान) यांचे कार्यालय येथे खालीलप्रमाणे ड्युटी लावण्यात येत आहे:-')
# fix leading tab: settext put literal \t in w:t; convert to w:tab
for t in E[10].iter(qn('w:t')):
    if t.text.startswith('\t'):
        t.text = t.text[1:]; tab = OxmlElement('w:tab'); t.addprevious(tab)
for i in (11, 12, 13, 14): body.remove(E[i])
R = [('श्री. हर्षल पाटील', 'शिपाई'), ('श्री. हेमंत जाधव', 'शिपाई'), ('श्री. प्र.के. चौधरी', 'शिपाई'), ('श्री. अक्षय गवस', 'शिपाई'),
     ('श्री. दिपेश कांबळे', 'शिपाई'), ('श्री. राहुल गोदियाल', 'शिपाई'), ('श्री. सु.म.गायकवाड', 'हवालदार'), ('श्री. घ.गो.साठे', 'नाईक'),
     ('श्री. प्र.पुं. जगताप', 'शिपाई'), ('श्री. ई. हु. पटेल', 'नाईक'), ('श्री.बा.ना.निकम', 'शिपाई'), ('श्री.विनोद जवंजाळ', 'शिपाई')]
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
tmp = docx.Document(); t = tmp.add_table(rows=1, cols=4); t.style = tmp.styles['Table Grid']
W = [Cm(1.5), Cm(5.5), Cm(3.0), Cm(6.0)]
def cell(c, txt, b, w, al):
    c.width = w; c.vertical_alignment = VA.CENTER; p = c.paragraphs[0]; p.alignment = al
    pf = p.paragraph_format; pf.space_after = Pt(2); pf.space_before = Pt(2)
    r = p.add_run(txt); r.bold = b; r.font.size = Pt(12)
    rf = r._element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), F)
    e = OxmlElement('w:szCs'); e.set(qn('w:val'), '24'); r._element.get_or_add_rPr().append(e)
    if b: r._element.get_or_add_rPr().append(OxmlElement('w:bCs'))
for i, h in enumerate(['अ.क्र.', 'नाव', 'पदनाम', 'ड्युटीचे ठिकाण']): cell(t.rows[0].cells[i], h, True, W[i], WA.CENTER)
for k, (n, p) in enumerate(R, 1):
    cs = t.add_row().cells
    cell(cs[0], str(k).translate(DEV), False, W[0], WA.CENTER); cell(cs[1], n, False, W[1], WA.LEFT)
    cell(cs[2], p, False, W[2], WA.LEFT); cell(cs[3], '', False, W[3], WA.LEFT)
t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), W): gc.set(qn('w:w'), str(int(w.twips)))
tl = OxmlElement('w:tblLayout'); tl.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(tl)
tbl = copy.deepcopy(t._tbl)
if tbl.tblPr.find(qn('w:tblStyle')) is not None: tbl.tblPr.remove(tbl.tblPr.find(qn('w:tblStyle')))
b_ = OxmlElement('w:tblBorders')
for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
    x = OxmlElement('w:' + s); x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), '4'); x.set(qn('w:space'), '0'); x.set(qn('w:color'), '000000'); b_.append(x)
tbl.tblPr.append(b_)
E[10].addnext(tbl)
settext(E[20], 'प्रत,')
C = ['मा. प्रधान सचिव व विधि परामर्शी यांचे स्वीय सहाय्यक, विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'मा. सचिव (विधि विधान) यांचे स्वीय सहाय्यक, विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'संबंधित कर्मचारी.',
     'निवड नस्ती, शिकाना, नागपूर.']
items = E[21:35]
for p, txt in zip(items, C): settext(p, txt)
for p in items[len(C):]: body.remove(p)
# items[3] got C[3]; remove leftover (items[4..13]) except none needed
for e in reversed(list(body)[:-1]):
    if e.tag == qn('w:p') and not ''.join(e.itertext()).strip(): body.remove(e)
    else: break
d.core_properties.author = ''
d.save(OUT)
print('ok')
