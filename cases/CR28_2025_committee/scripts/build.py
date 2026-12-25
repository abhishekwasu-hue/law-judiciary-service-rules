import sys, subprocess, json
import pymupdf as fitz
sys.path.insert(0, '/home/claude/law-judiciary-service-rules/tools')
import pkg3
from clean_meta import clean_pdf

R = '/home/claude/law-judiciary-service-rules/'
CORR = '/tmp/cr28/corr.pdf'
F = R + 'cases/desk-23/files/'
PARTS = [
    ('शासन निर्णय क्र. संकिर्ण-2025/प्र.क्र.28/का.6, दि. 17.12.2026 - समिती गठित करण्याबाबत', '/tmp/claude-0/kit/committee_gr.pdf', None, 0),
    ('मा. उच्च न्यायालयाचे प्रस्ताव पत्र क्र. B(Gen)-1001/2025/256, दि. 31.01.2025', CORR, (2, 4), 0),
    ('मा. न्यायमूर्ती श्री. एस. व्ही. कोतवाल व मा. न्यायमूर्ती श्री. एन. जे. जामदार यांच्या विशेष समितीचा अहवाल, दि. 30.01.2025 (बैठकांच्या इतिवृत्तासह)', CORR, (5, 11), 0),
    ("विशेष समितीच्या अहवालाचे परिशिष्ट 'अ' - पदनिहाय शिफारस केलेली वेतनश्रेणी व समर्थन", F + '171__Special_Committee_Report_pay_scales.pdf', None, 270),
    ('न्यायालयीन कर्मचारी संघटनांचे मा. मुख्य न्यायमूर्तींना निवेदन, दि. 26.02.2024 व मागणीची विवरणपत्रे', CORR, (12, 32), 0),
    ('मा. उच्च न्यायालयाचे पत्र क्र. B(Gen)-1001/2026/1536, दि. 08.09.2026', CORR, (54, 55), 0),
    ('मा. उच्च न्यायालयाचे पत्र क्र. B(Gen)-1001/2026/2144, दि. 23.11.2026 (खर्चाचा तपशील, परिशिष्ट A व B)', '/tmp/cr28/HC_23.11.2026_Annexure_A_B.pdf', None, 0),
    ('विधि व न्याय विभागाची टिप्पणी, दि. 28.07.2025 (वित्त विभागाच्या अभिप्रायास्तव)', F + '169__Note_28.07.2025_to_Finance.pdf', None, 0),
    ('प्रकरणाचा अद्ययावत गोषवारा, दि. 02.11.2026 (घटनाक्रम, आर्थिक भार व वित्त विभागाचे अभिप्राय)', F + '167__CR28_updated_summary_02.11.2026.pdf', None, 0),
    ('लोकप्रतिनिधी / संघटना यांच्याकडून प्राप्त निवेदनांची यादी (ऑगस्ट ते ऑक्टोबर 2026)', CORR, (33, 35), 0),
    ('मा. मुख्यमंत्री यांच्या अध्यक्षतेखालील दि. 26.11.2026 च्या बैठकीचे पत्र', F + '165__CMO_meeting_letter_26.11.2026.pdf', None, 0),
    ('शासन निर्णय क्र. संकीर्ण-2021/प्र.क्र.95/का.6, दि. 19.04.2022 - उच्च न्यायालयातील गट अ व ब कर्मचाऱ्यांची वेतनश्रेणी सुधारणा', R + 'pdf/gr/202204191549468012.pdf', None, 0),
    ('शासन निर्णय क्र. संकीर्ण-2021/98/प्र.क्र.32/का.6, दि. 19.04.2022 - उच्च न्यायालयातील सचिव संवर्गाची वेतनश्रेणी सुधारणा', R + 'pdf/gr/202204191851066912.pdf', None, 0),
    ('शासन निर्णय क्र. संकीर्ण-2022/प्र.क्र.104/का-6, दि. 11.01.2023 - उच्च न्यायालयातील गट अ ते ड कर्मचाऱ्यांची वेतनश्रेणी सुधारणा', R + 'pdf/gr/202301111807499612.pdf', None, 0),
    ('शुद्धिपत्रक, दि. 10.01.2025 (शासन निर्णय दि. 19.04.2022, प्र.क्र.95)', R + 'pdf/gr/202501101845352212.pdf', None, 0),
    ('महाराष्ट्र नागरी सेवा (सुधारित वेतन) नियम, 2009 व 2019 - संबंधित परिशिष्टे व वेतन मॅट्रिक्स', CORR, (219, 240), 0),
    ('मा. सर्वोच्च न्यायालय - Union of India and Others v. Makhan Chandra Roy, Civil Appeal No. 10608 of 1995, दि. 23.04.1997', '/tmp/claude-0/mcr/p14073.pdf', None, 0),
]
FONT = R + 'fonts/sakal-marathi/Sakal_Marathi_N_Ship.TTF'
DEV = str.maketrans('0123456789', '०१२३४५६७८९')


def part_doc(path, rng, rot):
    src = fitz.open(path); out = fitz.open()
    a, b = (rng if rng else (1, src.page_count))
    out.insert_pdf(src, from_page=a - 1, to_page=b - 1)
    if rot:
        for p in out: p.set_rotation((p.rotation + rot) % 360)
    return out


def index_pdf(rows, path, idx_pages):
    trs = ''.join(f'<tr><td>{i}</td><td class="l">{t}</td><td>{a}-{b}</td></tr>' if a != b else f'<tr><td>{i}</td><td class="l">{t}</td><td>{a}</td></tr>' for i, (t, a, b) in enumerate(rows, 1))
    html = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family: S; src: url('file://{FONT}'); }}
@page {{ size: A4; margin: 18mm 15mm 18mm 20mm; }}
body {{ font-family: S; font-size: 13pt; }}
h1 {{ text-align: center; font-size: 17pt; margin: 0 0 4px; }} .s {{ text-align: center; margin-bottom: 12px; }}
table {{ border-collapse: collapse; width: 100%; }} th, td {{ border: 1px solid #333; padding: 5px 7px; vertical-align: top; }}
th {{ background: #e8e8e8; }} td {{ text-align: center; }} td.l {{ text-align: left; }}
</style></head><body><h1>अनुक्रमणिका</h1>
<div class="s">राज्यातील दुय्यम न्यायालयांमधील बिगर न्यायिक कर्मचाऱ्यांच्या वेतनश्रेणी सुधारणेबाबत गठित समितीसाठी संदर्भ कागदपत्रे<br>(विधि व न्याय विभाग, नस्ती क्र. संकिर्ण-2025/143/प्र.क्र.28/का.6)</div>
<table><tr><th style="width:9%">अ.क्र.</th><th>कागदपत्र</th><th style="width:14%">पृष्ठ क्र.</th></tr>{trs}</table></body></html>"""
    import re
    parts = re.split(r'(<style>.*?</style>|<[^>]+>)', html, flags=re.S)
    html = ''.join(p if p.startswith('<') else p.translate(DEV) for p in parts)
    open('/tmp/claude-0/kit/index.html', 'w').write(html)
    js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file:///tmp/claude-0/kit/index.html');await p.waitForTimeout(500);await p.pdf({path:process.argv[2],format:'A4',printBackground:true,margin:{top:'18mm',bottom:'18mm',left:'20mm',right:'15mm'}});await b.close();})();"
    open('/tmp/claude-0/kit/r.js', 'w').write(js)
    subprocess.run(['node', '/tmp/claude-0/kit/r.js', path], check=True)
    return fitz.open(path).page_count


docs = [part_doc(p, r, rot) for _, p, r, rot in PARTS]
nidx = 1
for _ in range(3):
    rows, cur = [], nidx + 1
    for (t, *_), d in zip(PARTS, docs):
        rows.append((t, cur, cur + d.page_count - 1)); cur += d.page_count
    n = index_pdf(rows, '/tmp/claude-0/kit/index.pdf', nidx)
    if n == nidx: break
    nidx = n
out = fitz.open('/tmp/claude-0/kit/index.pdf')
toc = [[1, 'अनुक्रमणिका', 1]]
for (t, *_), d, (_, a, b) in zip(PARTS, docs, rows):
    out.insert_pdf(d); toc.append([1, t, a])
ff, fo = pkg3.stamp_font()
tot = out.page_count
for i in range(tot):
    pkg3.stamp_page(out[i], i + 1, tot, ff, fo, proposal=True)
out.set_toc(toc)
clean_pdf(out)
try:
    out.rewrite_images(dpi_threshold=200, dpi_target=150, quality=75)
except Exception as e:
    print('rewrite', e)
fn = '/tmp/claude-0/kit/Samiti Sandarbh Kagadpatre - Duyyam Nyayalay Vetanshreni.pdf'
out.save(fn, garbage=4, deflate=True)
import os
print(fn, tot, round(os.path.getsize(fn) / 1e6, 1), 'MB')
print(json.dumps(rows, ensure_ascii=False, indent=0))
