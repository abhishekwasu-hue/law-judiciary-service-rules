import docx, sys, os
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH as WA
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
F='DVOT-SurekhMR'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sudharit_adesh_data as OD
R=[(n,sp) for n,_,sp,_ in OD.A]+[(n,sp) for n,_,sp in OD.B]
assert len(R)==61 and len({n for n,_ in R})==61
DEV=str.maketrans('0123456789','०१२३४५६७८९')
def sf(r,size=12,bold=False):
    r.font.size=Pt(size); r.bold=bold
    rf=r._element.get_or_add_rPr().get_or_add_rFonts()
    for a in ('w:ascii','w:hAnsi','w:cs','w:eastAsia'): rf.set(qn(a),F)
    rp=r._element.get_or_add_rPr(); e=OxmlElement('w:szCs'); e.set(qn('w:val'),str(size*2)); rp.append(e)
    if bold: rp.append(OxmlElement('w:bCs'))
d=docx.Document(); s=d.sections[0]
s.page_width,s.page_height=Cm(21),Cm(29.7); s.left_margin=s.right_margin=Cm(2); s.top_margin=Cm(1.8); s.bottom_margin=Cm(1.5)
p=d.add_paragraph(); p.alignment=WA.CENTER; r=p.add_run('अधिकारी / कर्मचारी यादी'); sf(r,14,True); r.underline=True; p.paragraph_format.space_after=Pt(6)
W=[Cm(1.6),Cm(7.4),Cm(8.0)]
t=d.add_table(rows=1,cols=3); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
def cell(c,txt,b,w,al):
    c.width=w; c.vertical_alignment=VA.CENTER; p=c.paragraphs[0]; p.alignment=al
    p.paragraph_format.space_after=Pt(1); p.paragraph_format.space_before=Pt(1); sf(p.add_run(txt),12,b)
for i,h in enumerate(['अ.क्र.','नाव','पदनाम']): cell(t.rows[0].cells[i],h,True,W[i],WA.CENTER)
e=OxmlElement('w:tblHeader'); e.set(qn('w:val'),'true'); t.rows[0]._tr.get_or_add_trPr().append(e)
for k,(n,pd) in enumerate(R,1):
    cs=t.add_row().cells
    cell(cs[0],str(k).translate(DEV),False,W[0],WA.CENTER); cell(cs[1],n,False,W[1],WA.LEFT); cell(cs[2],pd,False,W[2],WA.LEFT)
    t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
for gc,w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')),W): gc.set(qn('w:w'),str(int(w.twips)))
tl=OxmlElement('w:tblLayout'); tl.set(qn('w:type'),'fixed'); t._tbl.tblPr.append(tl)
d.save(sys.argv[1]); print(len(R))
