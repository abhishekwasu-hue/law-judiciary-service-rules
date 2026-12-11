"""Office order relieving Shri Katwankar, on the camp-office order format (Shipai duty order). usage: python3 build_order.py SRC OUT"""
import copy, sys, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
d = docx.Document(sys.argv[1]); body = d.element.body; E = list(body)
def settext(p, txt):
    rs = p.findall(qn('w:r')); keep = copy.deepcopy(rs[0].find(qn('w:rPr'))) if rs and rs[0].find(qn('w:rPr')) is not None else None
    for ch in list(p):
        if ch.tag != qn('w:pPr'): p.remove(ch)
    for k, part in enumerate(txt.split('\t')):
        r = OxmlElement('w:r')
        if keep is not None: r.append(copy.deepcopy(keep))
        if k: r.append(OxmlElement('w:tab'))
        t = OxmlElement('w:t'); t.text = part; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve'); r.append(t); p.append(r)
settext(E[0], 'सन 2027-28 या आर्थिक वर्षाच्या कार्यक्रम अंदाजपत्रकाच्या कामासाठी श्री. विजय कातवणकर, सहायक कक्ष अधिकारी यांना कार्यमुक्त करण्याबाबत व अतिरिक्त कार्यभार सोपविण्याबाबत...')
settext(E[4], 'कार्यालयीन आदेश क्रमांक-विमंअ-2026/प्र.क्र.___/शिकाना')
settext(E[6], 'दिनांक:-___ डिसेंबर, 2026.')
settext(E[8], 'कार्यालयीन आदेश:-')
settext(E[10], '\tविधि व न्याय विभागाच्या कार्यालयीन आदेश क्रमांक इएसटी-2026/प्र.क्र.49/का.2, दिनांक 23 नोव्हेंबर, 2026 अन्वये महाराष्ट्र विधानमंडळाच्या हिवाळी अधिवेशन-2026 च्या कामकाजाकरिता नागपूर येथे नियुक्त करण्यात आलेले श्री. विजय कातवणकर, सहायक कक्ष अधिकारी यांना सन 2027-28 या आर्थिक वर्षाच्या कार्यक्रम अंदाजपत्रकाच्या कामासाठी दिनांक ___ डिसेंबर, 2026 (म.नं.) पासून अधिवेशनाच्या कामकाजातून कार्यमुक्त करण्यात येत आहे.')
p1 = copy.deepcopy(E[10]); settext(p1, '\tतसेच, श्री. कातवणकर यांच्याकडील का-4, का-21 व नोंदणी शाखा यांच्या अधिवेशनविषयक कामकाजाचा अतिरिक्त कार्यभार श्री. अनिल कसलोड, सहायक कक्ष अधिकारी (का-14 व का-23) यांच्याकडे त्यांच्या स्वतःच्या कामकाजाव्यतिरिक्त सोपविण्यात येत आहे.')
p2 = copy.deepcopy(E[10]); settext(p2, '\tसदर आदेश सक्षम प्राधिकाऱ्यांच्या मान्यतेने निर्गमित करण्यात येत आहे.')
body.remove(E[11]); E[10].addnext(p1); p1.addnext(p2)
C = ['मा. प्रधान सचिव व विधि परामर्शी यांचे स्वीय सहाय्यक, विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'उप सचिव (श्रीमती दबडे), विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'कक्ष अधिकारी, कार्यासन-2, विधि व न्याय विभाग, मंत्रालय, मुंबई.',
     'कक्ष अधिकारी, कार्यासन-25, विधि व न्याय विभाग, मंत्रालय, मुंबई.',
     'श्री. विजय कातवणकर, सहायक कक्ष अधिकारी, विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'श्री. अनिल कसलोड, सहायक कक्ष अधिकारी, विधि व न्याय विभाग, शिबीर कार्यालय, नागपूर.',
     'निवड नस्ती, शिकाना, नागपूर.']
items = E[18:22]
for p, txt in zip(items, C): settext(p, txt)
last = items[-1]
for txt in C[len(items):]:
    n = copy.deepcopy(last); settext(n, txt); last.addnext(n); last = n
d.core_properties.author = ''
d.save(sys.argv[2]); print('ok')
