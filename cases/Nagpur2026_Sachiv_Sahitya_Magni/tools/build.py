import sys
import docx
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH as WA, WD_BREAK
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn

F = 'DVOT-SurekhMR'
OFFICERS = [
    'मा. प्रधान सचिव व विधि परामर्शी',
    'मा. सचिव व वरिष्ठ विधि सल्लागार',
    'मा. सचिव (विधि विधान)',
]
ITEMS = [
    ('नॅपकिन', '२'), ('टॉवेल', '२'), ('कप बशी सेट (व्हीआयपी)', '६ नग'), ('ग्लास (व्हीआयपी)', '६ नग'),
    ('थर्मास', '१'), ('गुडनाईट', '१'), ('साबण', '२'), ('रूम फ्रेशनर', '२'), ('डस्टर', '२'),
    ('ट्रे (आवक/जावक)', '२'), ('मोठी डीश, मोठा चमचा (व्हीआयपी)', 'प्रत्येकी २'), ('डेटॉल हँड वॉश', '२'),
    ('बिसलेरी पाणी बॉक्स', '२'), ('टिश्यू पेपर', '२ बॉक्स'), ('कचऱ्याची टोपली', '३'), ('कुलूप', '२'),
    ('टी ट्रे', '२'), ('जग', '१'), ('छोटे चमचे', '६'), ('बाऊल', '२'),
]
DEV = str.maketrans('0123456789', '०१२३४५६७८९')


def run(p, text, bold=False, underline=False, size=13):
    r = p.add_run(text)
    r.bold = bold
    r.underline = underline
    r.font.size = Pt(size)
    rf = r._element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rf.set(qn(a), F)
    return r


def para(d, align=None, before=0, after=0, left=None):
    p = d.add_paragraph()
    pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.line_spacing = 1.15
    if align is not None:
        p.alignment = align
    if left is not None:
        pf.left_indent = Cm(left)
    return p


d = docx.Document()
s = d.sections[0]
s.page_width, s.page_height = Cm(21), Cm(29.7)
s.left_margin = s.right_margin = Cm(2.5)
s.top_margin, s.bottom_margin = Cm(3), Cm(2)
st = d.styles['Normal']
st.font.name = F
st.element.rPr.rFonts.set(qn('w:cs'), F)

for k, off in enumerate(OFFICERS):
    p = para(d, WA.RIGHT, before=0 if k else 0)
    run(p, f'विधि व न्याय विभाग / {off} यांचे कार्यालय', bold=True, underline=True)
    p = para(d, WA.RIGHT, after=18)
    run(p, 'दिनांक :        डिसेंबर, २०२६')
    p = para(d, WA.JUSTIFY, after=12, left=0)
    p.paragraph_format.first_line_indent = Cm(1.25)
    run(p, f'{off}, विधि व न्याय विभाग यांच्याकरिता खालीलप्रमाणे साहित्य पुरविण्यात यावे.')
    for i, (name, qty) in enumerate(ITEMS, 1):
        p = para(d, left=2.0, after=2)
        ts = p.paragraph_format.tab_stops
        ts.add_tab_stop(Cm(3.0))
        ts.add_tab_stop(Cm(11.0))
        ts.add_tab_stop(Cm(12.2))
        run(p, f'({str(i).translate(DEV)})\t{name}\t-\t{qty}')
    p = para(d, WA.RIGHT, before=48)
    run(p, f'{off.replace("मा. ", "")} यांचे स्वीय सहायक', bold=True)
    p = para(d, before=24)
    run(p, 'मालमत्ता व्यवस्थापक,')
    p = para(d)
    r = run(p, 'विधान भवन, नागपूर.')
    if k < len(OFFICERS) - 1:
        r.add_break(WD_BREAK.PAGE)

d.core_properties.author = ''
d.save(sys.argv[1])
