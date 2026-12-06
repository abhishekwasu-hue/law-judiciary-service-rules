import copy, sys, docx
from docx.oxml.ns import qn
d=docx.Document(sys.argv[1]); t0,t1=d.tables
V={r.cells[1].text.strip():(r.cells[1].text.strip(),r.cells[3].text.strip(),r.cells[4].text.strip()) for r in t0.rows[1:] if r.cells[1].text.strip()}
def v(no):
    k=[x for x in V if x.replace(' ','')==no.replace(' ','')][0]; return V[k]
G=[('MH 31 GD 0481','श्री. वि.व्ही.गायकवाड, श्री. किशोर शिंदे, श्री. संजय द. खेडेकर, श्री.म.द. कुलकर्णी, श्री.कि.भि.पाटील'),
('MH 28 AZ 2313','श्रीमती वि.वि. पुल्लीवार, श्रीम. शामबाला दबडे, श्रीमती सो.रा. साखरे, श्रीमती तन्वी करमरकर, श्रीम. शितल दातार, श्रीम. पद्मश्री महाजन'),
('MH 14 FC 2808','श्री.सा.ग.बोंद्रे, श्री. एस .एल. फुले, श्री.न.मो.पुसनाके, श्री.पु.म.राजपूत'),
('MH 38 G 360','श्री. अश्रफ पटेल, श्री. सु.दे. बोरकर, डॉ.र.वि.साळवे, श्री.भू.आ. भेंडारकर'),
('MH 43 G 0526','श्री. धनंजय केंद्रे, श्री. दनियाल जाधव, श्री. अतुल अनिल कानिटकर, श्री. सचिन कस्तुरे'),
('MH 28 C 6477','श्री.योगेश ठाकरे, श्री. महेंद्र दळवी, श्री. चंद्रवदन हगवणे, श्री. अनिकेत पवार, श्री. वैभव लांडगे पाटील'),
('MH 38 V 2120','श्री. शंभू पाटील, श्री. महेश माळी, श्री. अनिल कसलोड, श्री. विजय कातवणकर, श्री. शुभम जोशी'),
('MH 38 G 0368','श्री. अभिषेक वसू, श्री. आकाश कनिचे, श्री. संजय कुऱ्हे, श्री.अमोल महाजन, श्री.प्रदिप गडाख'),
('MH 38 G 0369','श्री. श्रीकृष्ण बचाटे, श्री. भोजराज मंथनवार, श्री.अनिकेत कापरे, श्री. विशाल पवार, श्री. पंकज यादव'),
('MH 42 H 5104','श्री. सुनिल फुलमाळी, श्री. सागर चव्हाण, श्री. पुनित वर्मा, श्री. गोपाल गुघाने'),
('MH 35 D 0497','टपालासाठी राखीव'),
('MH 25 C 6591','श्री. सु.म.गायकवाड, श्री. घ.गो.साठे, श्री. ई. हु. पटेल, श्री. हर्षल पाटील, श्री. हेमंत जाधव, श्री. प्र.के. चौधरी, श्री. अक्षय गवस, श्री. दिपेश कांबळे, श्री. राहुल गोदियाल, श्री. प्र.पुं. जगताप, श्री.प्र.सं. वनसे, श्री.विनोद जवंजाळ')]
# template run formatting per column from row 1
tpl=[]
for c in t1.rows[1].cells:
    rs=c._tc.findall('.//'+qn('w:r')); tpl.append(copy.deepcopy(rs[0].find(qn('w:rPr'))) if rs and rs[0].find(qn('w:rPr')) is not None else None)
def put(cell,ci,txt):
    tc=cell._tc; ps=tc.findall(qn('w:p'))
    for p in ps[1:]: tc.remove(p)
    p=ps[0]
    for ch in list(p):
        if ch.tag!=qn('w:pPr'): p.remove(ch)
    r=p.makeelement(qn('w:r'),{})
    if tpl[ci] is not None: r.append(copy.deepcopy(tpl[ci]))
    te=r.makeelement(qn('w:t'),{}); te.text=txt; te.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); r.append(te); p.append(r)
for i,(no,names) in enumerate(G):
    row=t1.rows[4+i]; vn,drv,mob=v(no)
    put(row.cells[1],1,vn); put(row.cells[2],2,drv); put(row.cells[3],3,mob); put(row.cells[4],4,names)
d.save(sys.argv[2])
for r in docx.Document(sys.argv[2]).tables[1].rows: print([c.text.replace('\n',' / ') for c in r.cells])
d=docx.Document(sys.argv[2]); t1=d.tables[1]
for r in list(t1.rows)[16:18]: t1._tbl.remove(r._tr)
d.save(sys.argv[2])
d=docx.Document(sys.argv[2]); tb=d.tables[1]._tbl
for tr in tb.findall(qn('w:tr')):
    tcs=tr.findall(qn('w:tc')); tcs[0].addnext(tcs[4])
g=tb.find(qn('w:tblGrid')); gc=g.findall(qn('w:gridCol')); gc[0].addnext(gc[4])
d.save(sys.argv[2])
for r in docx.Document(sys.argv[2]).tables[1].rows: print([c.text for c in r.cells])
