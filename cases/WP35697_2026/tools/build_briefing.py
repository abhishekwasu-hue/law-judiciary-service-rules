"""Briefing note for the Secretary (information only) on WP 35697/2026 (Rekha Rane & Ors., old pension).
Facts only from samples/specs/WP35697_2026_old-pension_finance-opinion.json and _parawise_GP-letter.json.
usage: python3 build_briefing.py OUT.docx   (then sakal_devanagari.py for Sakal Marathi + Devanagari digits)"""
import sys, docx
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

d = docx.Document()
s = d.sections[0]
s.page_height, s.page_width = Cm(29.7), Cm(21.0)
s.top_margin = s.bottom_margin = Cm(1.2); s.left_margin = Cm(2.0); s.right_margin = Cm(1.8)
st = d.styles['Normal']; st.font.name = 'Sakal Marathi'; st.font.size = Pt(11)
st.paragraph_format.space_after = Pt(2); st.paragraph_format.line_spacing = 1.0


def para(text='', bold_lead=None, bold=False, align=None, size=None, indent=None, after=None):
    p = d.add_paragraph()
    if align: p.alignment = align
    else: p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent); p.paragraph_format.first_line_indent = Cm(-0.6)
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
        if size: r.font.size = Pt(size)
    r = p.add_run(text); r.bold = bold
    if size: r.font.size = Pt(size)
    return p


def head(text):
    p = para(text, bold=True, after=2); p.paragraph_format.space_before = Pt(6)
    p.runs[0].underline = True


def item(n, text, lead=None):
    para(text, bold_lead=(f'({n}) ' + (lead or '')), indent=0.9)


def shade(cell, fill='E7E6E6'):
    tcPr = cell._element.get_or_add_tcPr(); sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), fill); tcPr.append(sh)


def table(rows, widths):
    t = d.add_table(rows=0, cols=len(widths)); t.style = 'Table Grid'
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].width = Cm(widths[j]); p = cells[j].paragraphs[0]
            p.paragraph_format.space_after = Pt(0); r = p.add_run(v); r.font.size = Pt(11)
            if i == 0: r.bold = True; shade(cells[j]); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.autofit = False
    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)
    d.add_paragraph().paragraph_format.space_after = Pt(0)


para('विधि व न्याय विभाग (कार्यासन 6)', bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=0)
para('ब्रीफिंग टिपण (मा. सचिव यांच्या माहितीस्तव)', bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=6)
para('रिट याचिका क्र. 35697/2026, श्रीमती रेखा विजयकुमार राणे व इतर 8 विरुद्ध महाराष्ट्र शासन व इतर '
     '(मा. उच्च न्यायालयातील अधिकाऱ्यांना जुनी निवृत्तिवेतन योजना लागू करण्याबाबत).', bold_lead='विषय :- ')

head('1. याचिका')
item(1, 'मा. मुंबई उच्च न्यायालय (सामान्य मूळ दिवाणी अधिकारिता); याचिका दि. 13.10.2026 रोजी प्रतिज्ञापित.')
item(2, 'प्रतिवादी :- (1) महाराष्ट्र शासन (मुख्य सचिव यांच्यामार्फत), (2) प्रधान सचिव, वित्त विभाग, '
        '(3) प्रधान सचिव, विधि व न्याय विभाग, (4) महाप्रबंधक, मा. उच्च न्यायालय, मुंबई.')
item(3, '9 याचिकाकर्ते मा. उच्च न्यायालय (मूळ शाखा), मुंबई यांच्या आस्थापनेवरील अधिकारी आहेत '
        '(इन्सॉल्व्हन्सी रजिस्ट्रार, फर्स्ट असिस्टंट टू कोर्ट रिसिव्हर, मास्टर व असिस्टंट प्रोथोनोटरी, असोसिएट). '
        'सर्वांची प्रथम नियुक्ती दि. 26.03.2007 ते दि. 09.06.2014 दरम्यान, म्हणजे दि. 01.11.2005 नंतर झाली आहे.')

head('2. मागणीचा आधार :- वेतननिश्चितीचा शासन निर्णय दि. 19.04.2022')
para('मा. उच्च न्यायालयाच्या प्रस्तावानुसार या विभागाच्या शासन निर्णय क्र. संकीर्ण-2021/प्र.क्र.95/का.6, दि. 19.04.2022 अन्वये '
     'विवरणपत्रातील अ.क्र. 1 ते 5 च्या पदांना (सेकंड असिस्टंट मास्टर, फर्स्ट असिस्टंट टू ऑफिशियल असायनी, सेकंड असिस्टंट टू कोर्ट रिसिव्हर, '
     'थर्ड असिस्टंट मास्टर व असोसिएट) दिवाणी न्यायाधीश (कनिष्ठ स्तर) यांची न्यायिक वेतनश्रेणी लागू करण्यात आली आहे. '
     'त्यासाठी विवरणपत्रात पुढील खंड आहे :-')
q = para('"The Pay Scale of Civil Judge Junior Division (ACP-I) i.e. Rs.33090-920-40450-1080-45850 with admissible allowances and '
         'perquisites including retirement benefits and service conditions as may be revised and made applicable from time to time '
         'w.e.f. 04/07/2003." (शासन निर्णय दि. 19.04.2022, विवरणपत्र, पृष्ठ 2)', bold=True)
q.paragraph_format.left_indent = Cm(0.9); q.paragraph_format.right_indent = Cm(0.5)
para('याचिकाकर्त्यांना या शासन निर्णयानुसार न्यायिक वेतनश्रेणी (J-2 ते J-4; एक याचिकाकर्ती ACP-I) मिळत आहे. '
     'वरील खंडातील "including retirement benefits and service conditions" या शब्दांच्या आधारे, न्यायाधीशांची वेतनश्रेणी लागू असल्याने '
     'न्यायिक अधिकाऱ्यांप्रमाणे (शासन निर्णय दि. 01.01.2020) जुनी निवृत्तिवेतन योजनाही लागू व्हावी, अशी त्यांची मागणी आहे. '
     'वेतन व थकबाकीचा लाभ दिला, परंतु सेवानिवृत्ती लाभाचा भाग दिला नाही, असे याचिकेत म्हटले आहे (याचिका परिच्छेद 9-10, 37).')

head('3. मागणी (प्रार्थना)')
item(1, 'शासन निर्णय दि. 19.04.2022 नुसार दिवाणी न्यायाधीश (कनिष्ठ स्तर) (पहिली आश्वासित प्रगती योजना) यांना लागू असलेले '
        'सर्व सेवानिवृत्ती लाभ व सेवाशर्ती अनुज्ञेय असल्याचे घोषित करून जुनी निवृत्तिवेतन योजना लागू करावी.')
item(2, 'या विभागाचे दि. 06.06.2025 चे पत्र व त्यानुसार प्रबंधक (मूळ शाखा) यांचे दि. 15.07.2025 चे पत्र रद्द करावे.')
item(3, 'आधार :- जनहित याचिका क्र. 188/2015 (दि. 11.08.2017), रिट याचिका क्र. 2853/2022 (दि. 10.03.2023), '
        'रिट याचिका क्र. 4759/2022 (दि. 29.02.2024) व D. S. Nakara v. Union of India (1983) 1 SCC 305 (अनुच्छेद 14 व 21).')

head('4. इतर लागू तरतुदी')
item(1, 'वित्त विभाग शासन निर्णय दि. 31.10.2005 :- दि. 01.11.2005 रोजी किंवा त्यानंतर नियुक्त कर्मचाऱ्यांना परिभाषित अंशदान '
        'निवृत्तिवेतन योजना लागू; महाराष्ट्र नागरी सेवा (निवृत्तिवेतन) नियम, 1982 व सर्वसाधारण भविष्य निर्वाह निधी योजना लागू नाही.')
item(2, 'शासन निर्णय दि. 01.01.2020 :- जनहित याचिका क्र. 188/2015 मधील आदेशानुसार, मा. मंत्रिमंडळाच्या मान्यतेने, दुय्यम न्यायालयातील '
        'दि. 01.11.2005 ते दि. 11.12.2019 या कालावधीत नियुक्त न्यायिक अधिकाऱ्यांनाच जुनी निवृत्तिवेतन योजना लागू.')

head('5. याचिकेपूर्वीची कार्यवाही')
table([
    ['दिनांक', 'कार्यवाही'],
    ['30.09.2023 ते 04.06.2024', 'याचिकाकर्त्यांची 3 निवेदने; मा. उच्च न्यायालयाने दि. 05.01.2024 रोजी शासनास अग्रेषित केली.'],
    ['27.09.2024', 'वित्त विभाग (सेवा-4) :- निर्णय दि. 01.01.2020 फक्त न्यायिक अधिकाऱ्यांना लागू; समकक्षतेची तपासणी विभागस्तरावर करावी; '
                   'असे संदर्भ वित्त विभागास सादर करणे उचित नाही.'],
    ['06.12.2024', 'मा. उच्च न्यायालय :- सदर पदे न्यायिक अधिकाऱ्यांच्या समकक्ष नाहीत; कर्तव्ये व जबाबदाऱ्या समान नाहीत.'],
    ['06.06.2025', 'विधि शाखेच्या (अ-शाखा) अभिप्रायानुसार (याचिकाकर्त्यांची पदे अनुच्छेद 229 अंतर्गत, तर न्यायिक सेवा अनुच्छेद 233 ते 237 अंतर्गत) '
                   'व वित्त विभागाच्या दुसऱ्या अभिप्रायानंतर (विधि शाखेचे अभिप्राय प्राथम्याने विचारात घ्यावेत), सक्षम प्राधिकाऱ्यांच्या मान्यतेने, '
                   'जुनी निवृत्तिवेतन योजना लागू करणे समर्थनीय नसल्याचे मा. उच्च न्यायालयास कळविले.'],
    ['15.07.2025', 'प्रबंधक (मूळ शाखा) यांनी याचिकाकर्त्यांना कळविले.'],
    ['01.12.2025 / 19.01.2026', 'फेरविचार निवेदन; सक्षम प्राधिकाऱ्याच्या निर्देशानुसार विचारात घेतले जाणार नसल्याचे कळविले.'],
    ['13.10.2026', 'रिट याचिका दाखल.'],
], [3.6, 13.3])

head('6. विभागाने तयार केलेली प्रारूपे')
item(1, 'याचिकेच्या अनुषंगाने वित्त विभागाचे अभिप्राय मागविण्याची टिप्पणी.')
item(2, 'प्रतिवादी क्र. 1 ते 3 यांचे परिच्छेदनिहाय अभिप्राय (इंग्रजी) व सरकारी वकील (मूळ शाखा) यांना पत्र :- '
        'शासनाच्या वतीने एकत्रित शपथपत्राचे प्रारूप शासनाच्या मान्यतेसाठी उपलब्ध करून देण्याची विनंती; प्रत वित्त विभागास.')

head('7. संबंधित प्रलंबित बाब')
para('मा. उच्च न्यायालयाने दि. 14.08.2026 रोजी याच संवर्गांसह न्यायिक वेतनश्रेणी लागू असलेल्या गैरन्यायिक पदांना शासन निर्णय दि. 10.07.2026 '
     'नुसार रोकड विरहीत वैद्यकीय सुविधा देण्याचा प्रस्ताव सादर केला आहे. त्यावर नस्ती क्र. संकीर्ण-2021/प्र.क्र.95/का.6 वर वित्त विभागाचे '
     'अभिप्राय मागविण्यात आले आहेत.')

head('8. पुढील कार्यवाही')
item(1, 'परिच्छेदनिहाय अभिप्राय विधीविषयक कामकाज चालविण्याचे नियम, 1984 मधील नियम 58 नुसार सरकारी वकील यांना पाठविणे व '
        'एकत्रित शपथपत्र दाखल करणे.')
item(2, 'पुढील सुनावणी दिनांक :- ____')

para('माहितीस्तव सादर.', align=WD_ALIGN_PARAGRAPH.LEFT).paragraph_format.space_before = Pt(8)
para('(कार्यासन 6)', align=WD_ALIGN_PARAGRAPH.RIGHT)
d.save(sys.argv[1])
