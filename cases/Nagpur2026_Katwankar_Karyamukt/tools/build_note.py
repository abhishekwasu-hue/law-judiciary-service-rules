"""Camp-office note on the owner's own format (src/Tippani_format_Abhi.docx): header, subject, 'सादर,' kept; body rewritten;
duplicate draft paragraphs removed. usage: python3 build_note.py SRC OUT"""
import copy, sys, docx
from docx.oxml.ns import qn
d = docx.Document(sys.argv[1]); P = d.paragraphs
for r in P[3].runs:
    if 'कार्यमुक्त करण्याबाबत.' in r.text: r.text = r.text.replace('कार्यमुक्त करण्याबाबत.', 'कार्यमुक्त करण्याबाबत व अतिरिक्त कार्यभार सोपविण्याबाबत.')
body_tpl, sign_tpl = copy.deepcopy(P[6]._p), copy.deepcopy(P[20]._p)
paras = [
 'विधि व न्याय विभाग, कार्यासन-25 यांनी सादर केलेल्या टिप्पणीत असे नमूद करण्यात आले आहे की, "वित्त विभागाच्या दिनांक 21.10.2026 रोजीच्या परिपत्रकान्वये सन 2027-28 या आर्थिक वर्षाचे कार्यक्रम अंदाजपत्रक तयार करणे व त्याचे मुद्रण करण्याचे कालबद्ध कामकाज श्री. कातवणकर यांच्याकडे सोपविण्यात आलेले आहे. सदर काम विहित मुदतीत पूर्ण करणे आवश्यक आहे. सध्या त्यांच्याकडील विधानमंडळविषयक कामकाज मर्यादित असून, संबंधित कार्यासन अधिकारी उपलब्ध आहेत." सदर टिप्पणीवर उप सचिव (श्रीमती दबडे) यांनी दिनांक 11.12.2026 रोजी स्वाक्षरी केली आहे.',
 'श्री. विजय कातवणकर, सहायक कक्ष अधिकारी यांची विधि व न्याय विभागाच्या कार्यालयीन आदेश क्रमांक इएसटी-2026/प्र.क्र.49/का.2, दिनांक 23.11.2026 अन्वये महाराष्ट्र विधानमंडळाच्या हिवाळी अधिवेशन-2026 च्या कामकाजासाठी नागपूर येथे नियुक्ती करण्यात आली आहे.',
 'सदर आदेशान्वये श्री. कातवणकर यांच्याकडे का-4, का-21 व नोंदणी शाखा यांचे अधिवेशनविषयक कामकाज सोपविण्यात आले आहे. तसेच, सदर आदेशान्वये श्री. अनिल कसलोड, सहायक कक्ष अधिकारी यांच्याकडे का-14 व का-23 यांचे अधिवेशनविषयक कामकाज सोपविण्यात आले आहे.',
 'सदर कार्यक्रम अंदाजपत्रकाच्या मुद्रित प्रती अर्थसंकल्प विधानमंडळास सादर केल्यानंतर त्याच दिवशी किंवा दुसऱ्या दिवशी मा. सदस्यांना उपलब्ध करून देणे आवश्यक आहे. सदर अंदाजपत्रकाचे मुद्रण छत्रपती संभाजीनगर येथील शासकीय मुद्रणालयात करावयाचे असल्याने, मुद्रणाच्या कामावर देखरेख ठेवण्यासाठी तेथे उपस्थित राहणे आवश्यक आहे. अंदाजपत्रकाच्या प्रथम मुद्रित प्रती तयार करण्यासाठी शासकीय मुद्रणालयात अंदाजे 3 ते 4 दिवसांचा कालावधी लागतो.',
 'उपरोक्त वस्तुस्थिती विचारात घेता, सन 2027-28 या आर्थिक वर्षाचे कार्यक्रम अंदाजपत्रक विहित कालमर्यादेत तयार करून त्याचे मुद्रण पूर्ण करण्यासाठी श्री. कातवणकर, सहायक कक्ष अधिकारी यांना विधानमंडळाच्या कामकाजातून तातडीने कार्यमुक्त करून त्यांच्याकडील का-4, का-21 व नोंदणी शाखा यांच्या अधिवेशनविषयक कामकाजाचा अतिरिक्त कार्यभार श्री. अनिल कसलोड, सहायक कक्ष अधिकारी यांच्याकडे सोपविणे आवश्यक आहे. सबब, त्याबाबतच्या कार्यालयीन आदेशाचे प्रारूप पृ.      /प.वि. वर मान्यतेस्तव सादर. मान्य झाल्यास आदेश निर्गमित करण्यात येईल.',
]
signers = [('अधिक्षक(विधि) तथा शिबीर कार्यालय उप प्रमुख', '(श्री. पाटील)'), ('कक्ष अधिकारी तथा शिबीर कार्यालय प्रमुख', '(श्री. पाटील)'), ('उप सचिव', '(श्रीमती दबडे)'), ('मा. प्रधान सचिव व विधि परामर्शी', '(श्री. खटी)')]  # one line each (Abhi's marking photo 11.12.2026)
body = d.element.body
for p in P[6:]: body.remove(p._p)
sect = body.find(qn('w:sectPr'))
def runs_of(p): return [r for r in p.findall(qn('w:r'))]
def make(tpl, num, text):
    p = copy.deepcopy(tpl); rs = runs_of(p)
    # tpl runs: '2.', ' ', '    ', '\t', then text runs -> keep number run + tab run, one text run
    rs[0].find(qn('w:t')).text = f'{num}.'
    for r in rs[1:3]: p.remove(r)
    tab_run = rs[3]
    for r in rs[4:]: p.remove(r)
    t = copy.deepcopy(rs[0]); t.find(qn('w:t')).text = text
    t.find(qn('w:t')).set('{http://www.w3.org/XML/1998/namespace}space', 'preserve'); tab_run.addnext(t)
    return p
for i, txt in enumerate(paras, 2): sect.addprevious(make(body_tpl, i, txt))
blank = copy.deepcopy(d.paragraphs[4]._p)
for k, (a, b) in enumerate(signers):
    for _ in range(2 if k == 0 else 1): sect.addprevious(copy.deepcopy(blank))
    p = copy.deepcopy(sign_tpl); rs = runs_of(p)
    rs[0].find(qn('w:t')).text = f'{a}  {b}'
    p.remove(rs[1])
    ppr = p.find(qn('w:pPr'))
    if ppr is None: ppr = p.makeelement(qn('w:pPr'), {}); p.insert(0, ppr)
    jc = ppr.find(qn('w:jc'))
    if jc is None: jc = ppr.makeelement(qn('w:jc'), {}); ppr.append(jc)
    jc.set(qn('w:val'), 'left')
    sect.addprevious(p)
for e in list(d.element.body.iter(qn('w:shd'))): e.getparent().remove(e)
d.save(sys.argv[2]); print('ok')
