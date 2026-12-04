import copy, sys, docx
from docx.oxml.ns import qn
d=docx.Document(sys.argv[1]); t=d.tables[0]
tpl_r=t.rows[1].cells[3]._tc.findall('.//'+qn('w:r'))[0]
RPR=copy.deepcopy(tpl_r.find(qn('w:rPr')))
JN='ज्योति नवीन इमारत, '
G160='160/02 खोल्याचे गाळे परिसरातील इमारत क्र. 01 मधील सदनिका क्र. 01/09'
RAJ='राजनगर येथील सदनिका क्र. 02/25'
RAVI='रवीनगर वसाहत येथील इमारत प्रकार 2, इमारत क्र. 3 चे निवासस्थान क्र. '
M={4:JN+'G-05 (सिंगल रुम)',5:JN+'B-301 (तिसरा मजला)',6:JN+'B-303 (तिसरा मजला)',
10:JN+'B-302 (तिसरा मजला)',11:JN+'B-302 (तिसरा मजला)',12:JN+'B-303 (तिसरा मजला)',
13:'रविभवन, कक्ष क्र. 36',14:'रविभवन, कक्ष क्र. 36',15:JN+'B-001 (तळ मजला)',16:JN+'B-002 (तळ मजला)',
17:JN+'G-06',18:JN+'B-306 (तिसरा मजला)',19:JN+'B-002 (तळ मजला)',20:JN+'B-001 (तळ मजला)',
21:JN+'B-003 (तळ मजला)',22:JN+'B-003 (तळ मजला)',23:JN+'B-305 (तिसरा मजला)',24:JN+'B-305 (तिसरा मजला)',
25:JN+'B-201 (दुसरा मजला)',26:JN+'B-203 (दुसरा मजला)',27:JN+'B-202 (दुसरा मजला)',28:JN+'B-202 (दुसरा मजला)',
29:JN+'B-205 (दुसरा मजला)',30:JN+'B-203 (दुसरा मजला)',31:JN+'B-203 (दुसरा मजला)',32:JN+'B-201 (दुसरा मजला)',
33:JN+'B-201 (दुसरा मजला)',34:JN+'B-204 (दुसरा मजला)',35:JN+'B-204 (दुसरा मजला)',36:JN+'B-304 (तिसरा मजला)',
37:JN+'B-204 (दुसरा मजला)',38:JN+'B-205 (दुसरा मजला)',39:JN+'B-205 (दुसरा मजला)',40:JN+'B-304 (तिसरा मजला)',
41:G160,42:G160,43:G160,44:G160,
45:RAVI+'3/10',46:RAVI+'3/10',47:RAVI+'3/11',48:RAVI+'3/11',49:RAVI+'3/12',50:RAVI+'3/12',
51:JN+'B-306 (तिसरा मजला)',52:JN+'B-206 (दुसरा मजला)',53:JN+'B-202 (दुसरा मजला)',54:JN+'B-206 (दुसरा मजला)',
55:'160/02 खोल्याचे गाळे परिसरातील बॅरेक क्र. 07 खोली क्र. 09/अ',
57:RAJ,58:RAJ,59:RAJ,60:RAJ,61:RAVI+'3/11',62:RAVI+'3/10'}
for ri,txt in M.items():
    tc=t.rows[ri]._tr.findall(qn('w:tc'))[3]
    tcpr=tc.find(qn('w:tcPr'))
    vm=tcpr.find(qn('w:vMerge')) if tcpr is not None else None
    if vm is not None: tcpr.remove(vm)
    ps=tc.findall(qn('w:p'))
    for p in ps[1:]: tc.remove(p)
    p=ps[0]
    for ch in list(p):
        if ch.tag!=qn('w:pPr'): p.remove(ch)
    r=p.makeelement(qn('w:r'),{}); r.append(copy.deepcopy(RPR))
    te=r.makeelement(qn('w:t'),{}); te.text=txt; r.append(te); p.append(r)
d.save(sys.argv[2])
# report
d=docx.Document(sys.argv[2])
for row in d.tables[0].rows: print(row.cells[0].text.strip(),'|',row.cells[1].text.strip(),'|',row.cells[3].text.strip())
