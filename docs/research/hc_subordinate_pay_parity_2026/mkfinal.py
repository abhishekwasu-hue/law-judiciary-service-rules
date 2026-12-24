"""Final package: gist report (with merged-PDF page refs) + all State proof PDFs in one PDF.
python3 mkfinal.py  ->  /tmp/rs/final/<NAME>.pdf and .docx"""
import json, re, sys, os, subprocess, docx, docx.oxml.ns
import pymupdf as fitz
from docx.shared import Pt, Cm
from docx.enum.section import WD_ORIENT
sys.path.insert(0, '/tmp/rs'); sys.path.insert(0, '/home/claude/law-judiciary-service-rules/tools')
from mkreport2_helpers import newdoc, P, H, B, save
from mkreport2_helpers import T as _T
import pkg3
from clean_meta import clean_pdf

ORDER = ['MAHARASHTRA', 'UTTAR_PRADESH', 'DELHI', 'KARNATAKA', 'HARYANA', 'UTTARAKHAND',
         'KERALA', 'TELANGANA', 'ANDHRA_PRADESH', 'GUJARAT', 'WEST_BENGAL', 'PUNJAB', 'ODISHA', 'CHHATTISGARH',
         'JHARKHAND', 'ASSAM', 'HIMACHAL_PRADESH', 'GOA', 'MEGHALAYA',
         'TAMIL_NADU', 'RAJASTHAN', 'MADHYA_PRADESH', 'BIHAR', 'JAMMU_KASHMIR', 'MANIPUR', 'TRIPURA', 'SIKKIM']
S = {c: json.load(open(f'/tmp/rs/t3/{c}.json')) for c in ORDER}
X = {c: json.load(open(f'/tmp/rs/proof/{c}_index.json')) for c in ORDER}
NP = {c: fitz.open(f'/tmp/rs/proof/{c}.pdf').page_count for c in ORDER}
OUTD = '/tmp/rs/final'; os.makedirs(OUTD, exist_ok=True)
NAME = 'HC va Duyyam Nyayalay Vetanshreni Tulnatmak Ahwal va Purava'
PREF = re.compile(r'पृ\.\s*([0-9][0-9,\-– ]*)')


def T(d, rows, widths, size=9):
    _T(d, rows, widths, size)
    t = d.tables[-1]; t.autofit = False
    for j, gc in enumerate(t._tbl.tblGrid.findall(docx.oxml.ns.qn('w:gridCol'))):
        gc.set(docx.oxml.ns.qn('w:w'), str(int(widths[j] * 567)))
    for row in t.rows:
        for j, c in enumerate(row.cells): c.width = Cm(widths[j])


def fix(v):
    return re.sub(r'\bS-(\d+)', r'एस-\1', v or '')


def local_pages(s):
    out = []
    for m in PREF.finditer(s or ''):
        for part in m.group(1).replace('–', '-').split(','):
            part = part.strip()
            if not part: continue
            if '-' in part:
                a, b = [x.strip() for x in part.split('-', 1)]
                if a.isdigit() and b.isdigit(): out += [int(a), int(b)] if int(b) > int(a) else [int(a)]
            elif part.isdigit(): out.append(int(part))
    seen = []
    for p in out:
        if p not in seen: seen.append(p)
    return seen


def ref(c, s, cap):
    ps = [p for p in local_pages(s) if 1 <= p <= NP[c]][:cap]
    return ('पृ. ' + ', '.join(str(OFF[c] + p) for p in ps)) if ps else ''


def landscape(d):
    s = d.sections[-1]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = Cm(29.7), Cm(21.0)
    s.left_margin = s.right_margin = Cm(1.8); s.top_margin = s.bottom_margin = Cm(1.6)


def counts(c):
    k = {'उच्च न्यायालय जास्त': 0, 'समान': 0, 'दुय्यम न्यायालय जास्त': 0}
    for r in S[c]['rows']: k[r['result_mr']] = k.get(r['result_mr'], 0) + 1
    return k


def names(cs):
    cs = [S[c]['state_mr'] for c in cs]
    return ', '.join(cs[:-1]) + ' व ' + cs[-1] if len(cs) > 1 else (cs[0] if cs else '')


def state_part(d, c, n):
    st, x = S[c], X[c]
    has_emp = any(r['state_emp_mr'] for r in st['rows'])
    dc_head = 'दुय्यम न्यायालयातील समकक्ष पद' + (' (राज्य शासकीय वेतनश्रेणी)' if c == 'MAHARASHTRA' else '')
    head = ['अ.क्र.', 'उच्च न्यायालयातील पद', 'उच्च न्यायालय वेतन', dc_head, 'दुय्यम न्यायालय वेतन']
    w = [1.0, 4.4, 3.4, 5.2, 3.4]
    if has_emp:
        head.append('राज्य शासकीय कर्मचारी (समकक्ष पद व वेतन)'); w = [1.0, 3.6, 3.0, 4.1, 3.0, 4.2]
    head += ['स्थिती', 'पुरावा']; w += [2.2, 3.6]
    rows = [head]
    for i, (r, xr) in enumerate(zip(st['rows'], x['rows']), 1):
        a = [str(i), r['post_hc_mr'], fix(r['hc']), r['post_dc_mr'], fix(r['dc'])]
        if has_emp: a.append(fix(r['state_emp_mr']))
        h, dd = ref(c, xr.get('hc_ref'), 2), ref(c, xr.get('dc_ref'), 2)
        a += [r['result_mr'], '; '.join(t for t in (('उ.न्या. ' + h) if h else '', ('दु.न्या. ' + dd) if dd else '') if t)]
        rows.append(a)
    a0, a1 = OFF[c] + 1, OFF[c] + NP[c]
    H(d, f'{n}. {st["state_mr"]} — पदनिहाय तुलना (पुरावा पृ. {a0}–{a1})')
    P(d, 'वेतनाचा आधार: ' + fix(st['matrix_note_mr']), size=10)
    T(d, rows, w, size=9)
    q1, q2 = ref(c, x.get('q1_ref'), 3), ref(c, x.get('q2_ref'), 3)
    B(d, '(अ) उच्च न्यायालय कर्मचाऱ्यांचे वेतन राज्य शासकीय कर्मचाऱ्यांपेक्षा जास्त आहे काय? — ' + st['q1']['answer_mr'] + '. ' + fix(st['q1']['basis_mr']) + (f' ({q1})' if q1 else ''))
    B(d, '(ब) दुय्यम न्यायालय कर्मचाऱ्यांचे वेतन उच्च न्यायालयाप्रमाणे वाढविण्यात आले आहे काय? — ' + st['q2']['answer_mr'] + '. ' + fix(st['q2']['basis_mr']) + (f' ({q2})' if q2 else ''))
    k = counts(c)
    P(d, f'तुलना केलेली पदे: {len(st["rows"])} — ' + '; '.join(f'{a}: {b}' for a, b in k.items() if b) + '.', b=True, size=10)


def build_report(out):
    d = newdoc(); landscape(d)
    P(d, 'उच्च न्यायालय कर्मचारी व दुय्यम न्यायालय कर्मचारी यांच्या वेतनश्रेणींचा राज्यनिहाय तुलनात्मक अहवाल', b=True, size=15, align='c')
    P(d, f'(7 व्या वेतन आयोगानुसार वेतन मॅट्रिक्स स्तर व प्रारंभिक वेतन; महाराष्ट्र व इतर {len(ORDER) - 1} राज्ये / केंद्रशासित प्रदेश; दि. 24.12.2026)', size=11, align='c')
    H(d, '1. उद्देश')
    P(d, 'महाराष्ट्रात उच्च न्यायालयातील कर्मचाऱ्यांची वेतनश्रेणी शासन निर्णय दि. 19.04.2022 (दोन) व दि. 11.01.2023 अन्वये वाढविण्यात आली असून ती राज्य शासकीय कर्मचाऱ्यांपेक्षा अधिक आहे. दुय्यम न्यायालयातील कर्मचाऱ्यांना राज्य शासकीय कर्मचाऱ्यांप्रमाणे वेतनश्रेणी लागू आहे. "समान काम समान वेतन" या तत्त्वाच्या आधारे उच्च न्यायालयाची वेतनश्रेणी दुय्यम न्यायालयातील कर्मचाऱ्यांना लागू करण्याची मागणी आहे (नस्ती संकिर्ण-2025/143/प्र.क्र.28/का.6). त्या अनुषंगाने प्रत्येक राज्याबाबत खालील दोन प्रश्न तपासण्यात आले आहेत:-')
    B(d, '(अ) त्या राज्यातील उच्च न्यायालय कर्मचाऱ्यांची वेतनश्रेणी राज्य शासकीय कर्मचाऱ्यांपेक्षा वाढविण्यात आली आहे काय?')
    B(d, '(ब) असल्यास, त्या राज्यातील दुय्यम न्यायालय कर्मचाऱ्यांची वेतनश्रेणी उच्च न्यायालयाप्रमाणे वाढविण्यात आली आहे काय?')
    P(d, f'सर्व आकडे 7 व्या वेतन आयोगानुसार वेतन मॅट्रिक्सचा स्तर व त्या स्तराचे प्रारंभिक वेतन (रुपये) या स्वरूपात आहेत. ज्या राज्यांत वेतन मॅट्रिक्स नाही, तेथे त्या राज्याची सुधारित वेतनश्रेणी दिली आहे. प्रत्येक आकड्याचा पुरावा या अहवालासोबत जोडला असून (पृ. {OFF[ORDER[0]] + 1} ते {TOTAL}), पुराव्यातील संबंधित ओळ पिवळ्या रंगाने दर्शविली आहे. कंसातील पृष्ठ क्रमांक हे या एकत्रित PDF मधील पृष्ठ क्रमांक आहेत.', size=11)

    H(d, '2. राज्यनिहाय निष्कर्ष (सारांश तक्ता)')
    rows = [['अ.क्र.', 'राज्य', '(अ) उच्च न्यायालय वेतन राज्य शासकीय कर्मचाऱ्यांपेक्षा जास्त?', '(ब) दुय्यम न्यायालय वेतन उच्च न्यायालयाप्रमाणे वाढविले?', 'पदनिहाय तुलना (उच्च न्यायालय जास्त / समान / दुय्यम न्यायालय जास्त)', 'पुरावा']]
    for i, c in enumerate(ORDER, 1):
        k = counts(c)
        rows.append([str(i), S[c]['state_mr'], S[c]['q1']['answer_mr'], S[c]['q2']['answer_mr'],
                     f"{k['उच्च न्यायालय जास्त']} / {k['समान']} / {k['दुय्यम न्यायालय जास्त']} (एकूण {len(S[c]['rows'])} पदे)",
                     f'पृ. {OFF[c] + 1}–{OFF[c] + NP[c]}'])
    T(d, rows, [1.2, 4.6, 5.0, 5.0, 6.4, 3.4], size=10)

    H(d, '3. निष्कर्ष')
    oth = [c for c in ORDER if c != 'MAHARASHTRA']
    yes = [c for c in oth if S[c]['q1']['answer_mr'] == 'होय']
    part = [c for c in oth if S[c]['q1']['answer_mr'] == 'अंशतः']
    no = [c for c in oth if S[c]['q1']['answer_mr'] == 'नाही']
    mh = OFF['MAHARASHTRA']
    B(d, f'(अ) महाराष्ट्र: उच्च न्यायालय कर्मचाऱ्यांची वेतनश्रेणी शासन निर्णयांद्वारे राज्य शासकीय वेतनश्रेणीपेक्षा वाढविण्यात आली आहे (पृ. {mh + 1}–{mh + 8}). दुय्यम न्यायालय कर्मचारी राज्य शासकीय वेतनश्रेणीवर आहेत. तुलना केलेल्या सर्व {len(S["MAHARASHTRA"]["rows"])} पदांमध्ये उच्च न्यायालयाचे वेतन जास्त आहे (उदा. लिपिक एस-10 (29,200) व एस-6 (19,900); शिपाई एस-3 (16,600) व एस-1 (15,000)).')
    B(d, f'(ब) उच्च न्यायालय कर्मचाऱ्यांचे वेतन राज्य शासकीय कर्मचाऱ्यांपेक्षा जास्त असलेली राज्ये: {names(yes)}. अंशतः जास्त (काही संवर्ग किंवा सचिवालयाच्या धर्तीवर): {names(part)}. राज्य शासकीय वेतनश्रेणीइतकेच: {names(no)}.')
    q2no = [c for c in yes + part if S[c]['q2']['answer_mr'] == 'नाही']
    B(d, f'(क) उच्च न्यायालयाचे वेतन जास्त असलेल्या राज्यांपैकी {names(q2no)} येथे दुय्यम न्यायालय कर्मचाऱ्यांची वेतनश्रेणी उच्च न्यायालयाप्रमाणे वाढविण्यात आलेली नाही.')
    dl = OFF['DELHI']
    B(d, f'(ड) दिल्ली: मा. दिल्ली उच्च न्यायालयाच्या रिट याचिका (सी) क्र. 484/1988 (दि. 02.05.2008) व रिट याचिका (सी) क्र. 5392/2011 (दि. 09.07.2015) मधील न्यायनिर्णयांनुसार काही संवर्गांना दि. 01.01.1996 पासून उच्च न्यायालय कर्मचाऱ्यांशी समानता देण्यात आली. लिपिकवर्गीय संवर्ग अद्याप एक स्तर कमी आहे. रिट याचिका (सी) क्र. 3518/2024 (दि. 04.12.2025, परि. 35) मध्ये दोन्ही कर्मचारी वेगवेगळ्या नियमांनी नियंत्रित असल्याने समानतेचा दावा करता येत नाही, असे मा. उच्च न्यायालयाने नमूद केले आहे (पृ. {dl + 26}, {dl + 28}).')
    dch = [c for c in no if counts(c)['दुय्यम न्यायालय जास्त']]
    B(d, f'(इ) {names(no)} या राज्यांत उच्च न्यायालय कर्मचारी राज्य शासकीय वेतनश्रेणीवरच आहेत; बहुतेक पदांचा स्तर उच्च न्यायालय व दुय्यम न्यायालयात समान आहे.' + (f' {names(dch)} येथे काही संवर्गांत दुय्यम न्यायालय कर्मचाऱ्यांचे वेतन उच्च न्यायालयापेक्षा जास्त आहे.' if dch else ''))
    B(d, '(ई) उच्च न्यायालय कर्मचाऱ्यांचे वेतन राज्य शासकीय कर्मचाऱ्यांपेक्षा वाढविलेल्या कोणत्याही अभ्यासलेल्या राज्यात दुय्यम न्यायालयातील सर्व संवर्गांना उच्च न्यायालयाची वेतनश्रेणी शासन आदेशाने लागू करण्यात आलेली नाही; दिल्लीत ती न्यायनिर्णयांद्वारे काही संवर्गांपुरती आहे.')

    for n, c in enumerate(ORDER, 4):
        d.add_page_break(); state_part(d, c, n)

    d.add_page_break()
    H(d, f'{len(ORDER) + 4}. पुरावा दस्तऐवजांची सूची')
    rows = [['अ.क्र.', 'राज्य', 'दस्तऐवज', 'पृ.']]
    k = 0
    for c in ORDER:
        for doc in X[c]['docs']:
            pp = local_pages('पृ. ' + str(doc.get('proof_pages') or ''))
            pp = [p for p in pp if 1 <= p <= NP[c]]
            if not pp: continue
            k += 1
            rr = f'{OFF[c] + pp[0]}' + (f'–{OFF[c] + pp[-1]}' if len(pp) > 1 and pp[-1] != pp[0] else '')
            url = doc.get('url') or ''
            rows.append([str(k), S[c]['state_mr'], doc['title'] + ((' — ' + url) if url.startswith('http') else ''), rr])
    T(d, rows, [1.2, 3.4, 18.4, 2.6], size=8)
    save(d, out)


def topdf(docx_path):
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', OUTD, docx_path], check=True, capture_output=True)
    return docx_path[:-5] + '.pdf'


OFF, TOTAL = {}, 0
R = 40
for it in range(4):
    cum = R
    for c in ORDER: OFF[c] = cum; cum += NP[c]
    TOTAL = cum
    rp = f'{OUTD}/{NAME}_ahwal.docx'
    build_report(rp)
    rpdf = topdf(rp)
    n = fitz.open(rpdf).page_count
    print('iter', it, 'report pages', n, 'assumed', R)
    if n == R or (it and n < R): break
    R = n

out = fitz.open(rpdf)
ff, fo = pkg3.stamp_font()
while out.page_count < R:
    pg = out.new_page(width=out[-1].rect.width, height=out[-1].rect.height)
    pg.insert_text((pg.rect.width / 2 - 150, pg.rect.height / 2), f'पुरावा दस्तऐवज (पृ. {R + 1} ते {TOTAL})', fontsize=22, fontname='pkgstamp', fontfile=ff)
toc = [[1, 'अहवाल (गोषवारा)', 1]]
for c in ORDER:
    src = fitz.open(f'/tmp/rs/proof/{c}.pdf')
    out.insert_pdf(src)
    toc.append([1, f'पुरावा — {S[c]["state_mr"]}', OFF[c] + 1])
    for lvl, title, pg in src.get_toc():
        if pg >= 1: toc.append([min(lvl, 2) + 1, title, OFF[c] + pg])
ff, fo = pkg3.stamp_font()
for i in range(R, out.page_count):
    pkg3.stamp_page(out[i], i + 1, out.page_count, ff, fo)
out.set_toc(toc)
fin = f'{OUTD}/{NAME}.pdf'
clean_pdf(out)
try:
    out.rewrite_images(dpi_threshold=160, dpi_target=115, quality=62)
except Exception as e: print('rewrite_images', e)
out.save(fin, garbage=4, deflate=True)
print(fin, out.page_count, round(os.path.getsize(fin) / 1e6, 1), 'MB')
