import copy, sys, docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
IN, MODEL, OUT = sys.argv[1:4]
d = docx.Document(IN); m = docx.Document(MODEL)
mb = list(m.element.body); body = d.element.body
sect = body.find(qn('w:sectPr'))
TXT = ("महाराष्ट्र विधानमंडळाचे हिवाळी अधिवेशन-2026 नागपूर येथे दि. 07.12.2026 पासून सुरू होणार आहे. "
 "विधानमंडळाच्या हिवाळी अधिवेशनाच्या कामकाजाकरिता विधि व न्याय विभागाचे शिबीर कार्यालय बॅरेक्स क्र. 7 व 10, "
 "विधानभवन परिसर, सिव्हील लाईन्स, नागपूर येथे दि. 02.12.2026 (म.पु.) पासून सुरू करण्यात आले आहे. "
 "मा. प्रधान सचिव व विधि परामर्शी, मा. सचिव व वरिष्ठ विधि सल्लागार तसेच मा. सचिव (विधि विधान), विधि व न्याय विभाग "
 "यांना पाठविण्यात येणारा विधानमंडळ हिवाळी अधिवेशन-2026 शी संबंधित सर्व पत्रव्यवहार व इतर कागदपत्रे/नस्त्या "
 "उपरोक्त पत्त्यावर पाठविण्याबाबत, तसेच शिबीर कार्यालयाचा दूरध्वनी क्रमांक व ई-मेल आयडी कळविण्याबाबत "
 "सर्व संबंधितांना सूचित करण्यास हरकत नसावी.")
# page break
for e in reversed(list(body)[:-1]):
    if e.tag == qn('w:p') and not ''.join(e.itertext()).strip() and 'w:br' not in e.xml: body.remove(e)
    else: break
for i in range(27, 36):
    e = copy.deepcopy(mb[i])
    if i == 27:
        ppr = e.find(qn('w:pPr')); ppr.insert(0, OxmlElement('w:pageBreakBefore'))
    if i == 28:
        runs = e.findall(qn('w:r'))
        for x in runs[3:]: e.remove(x)
        nr = copy.deepcopy(runs[2])
        for ch in list(nr):
            if ch.tag != qn('w:rPr'): nr.remove(ch)
        t = OxmlElement('w:t'); t.text = TXT; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        nr.append(t); e.append(nr)
    sect.addprevious(e)
d.save(OUT)
