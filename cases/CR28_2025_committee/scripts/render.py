import json, re, sys, subprocess, html as H
import pymupdf as fitz
sys.path.insert(0, '/home/claude/law-judiciary-service-rules/tools')
from clean_meta import clean_pdf
import pkg3
FONT = '/home/claude/law-judiciary-service-rules/fonts/sakal-marathi/Sakal_Marathi_N_Ship.TTF'
DEV = str.maketrans('0123456789', '०१२३४५६७८९')
NAMES = {'T2': '02 Padnihay Vetanshreni Tabhta', 'T3': '03 Samakaksha Rajya Samvarg Vetanshreni', 'T4': '04 Nyaynirnay Sankalan', 'T5': '05 Vetan Ayog Itihas'}


def e(x): return H.escape(str(x))


DEVA = re.compile(r'[\u0900-\u097F]')


def td(x):
    return f'<td class="en">{e(x)}</td>' if not DEVA.search(str(x)) else f'<td>{e(x)}</td>'


def build(t):
    d = json.load(open(f'/tmp/ck/{t}/result.json'))
    ev = fitz.open(f'/tmp/ck/{t}/evidence.pdf')
    h = [f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family: S; src: url('file://{FONT}'); }}
@page {{ size: A4 landscape; margin: 12mm 12mm 14mm 12mm; }}
body {{ font-family: S; font-size: 11pt; color: #111; }}
h1 {{ font-size: 16pt; text-align: center; margin: 0 0 8px; }} h2 {{ font-size: 13pt; margin: 14px 0 6px; background: #e9eef5; padding: 4px 8px; }}
table {{ border-collapse: collapse; width: 100%; margin-bottom: 6px; }} th, td {{ border: 1px solid #555; padding: 3px 5px; vertical-align: top; font-size: 9.5pt; }}
th {{ background: #dde3ea; }} tr {{ page-break-inside: avoid; }} ul {{ margin: 4px 0; padding-left: 20px; }} li {{ margin: 2px 0; }}
.n {{ font-size: 9.5pt; }} .en {{ font-family: 'Times New Roman', 'Liberation Serif', serif; }} .box {{ border: 1px solid #888; padding: 6px 10px; margin: 6px 0; }}
</style></head><body><h1>{e(d['title_mr'])}</h1>"""]
    h.append('<div class="box">संदर्भ पद्धत: प्रत्येक ओळीतील "S1, पृ. …" हा खालील स्रोत-सूचीतील स्रोत व त्याचे मूळ पृष्ठ आहे. वापरलेली मूळ पाने या PDF च्या शेवटी "पुरावा" भागात पिवळ्या रंगाने दर्शविली आहेत; तेथील प्रत्येक पानाखाली "पुरावा पृ. N" असा क्रमांक आहे (स्रोत-सूचीतील "पुरावा पृ." स्तंभ पहा).</div>')
    if d.get('intro_mr'):
        h.append('<ul>' + ''.join(f'<li>{e(x)}</li>' for x in d['intro_mr']) + '</ul>')
    for tb in d['tables']:
        h.append(f'<h2>{e(tb["caption_mr"])}</h2><table><tr>' + ''.join(f'<th>{e(c)}</th>' for c in tb['columns']) + '</tr>')
        for r in tb['rows']:
            h.append('<tr>' + ''.join(td(c) for c in r) + '</tr>')
        h.append('</table>')
        if tb.get('notes_mr'):
            h.append('<ul class="n">' + ''.join(f'<li>{e(x)}</li>' for x in tb['notes_mr']) + '</ul>')
    if d.get('findings_mr'):
        h.append('<h2>स्रोतांवरून दिसणारी वस्तुस्थिती</h2><ul>' + ''.join(f'<li>{e(x)}</li>' for x in d['findings_mr']) + '</ul>')
    if d.get('gaps_mr'):
        h.append('<h2>उपलब्ध नसलेली माहिती / मागवावयाची कागदपत्रे</h2><ul>' + ''.join(f'<li>{e(x)}</li>' for x in d['gaps_mr']) + '</ul>')
    h.append('<h2>स्रोत-सूची</h2><table><tr><th>क्र.</th><th>स्रोत</th><th>दिनांक</th><th>मूळ ठिकाण</th><th>वापरलेली पाने</th><th>पुरावा पृ.</th></tr>')
    for s in d['sources']:
        ep = s.get('evidence_pages', '')
        ep = ', '.join(map(str, ep)) if isinstance(ep, list) else ep
        loc = re.sub(r'/home/claude/law-judiciary-service-rules/|/tmp/\S+', lambda m: '' if m.group(0).startswith('/tmp') else 'repo: ', str(s.get('url_or_path', '')))
        h.append(f"<tr><td>{e(s['id'])}</td><td>{e(s['title'])}</td><td>{e(s.get('date',''))}</td><td>{e(loc)}</td><td>{e(s.get('pages_used',''))}</td><td>{e(ep)}</td></tr>")
    h.append('</table></body></html>')
    page = ''.join(h)
    parts = re.split(r'(<style>.*?</style>|<[^>]+>)', page, flags=re.S)
    page = ''.join(p if p.startswith('<') else p for p in parts)  # keep digits as in sources (tables carry scales/codes)
    open(f'/tmp/ck/{t}/report.html', 'w').write(page)
    js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto(process.argv[2]);await p.waitForTimeout(600);await p.pdf({path:process.argv[3],format:'A4',landscape:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style=\"font-size:8px;width:100%;text-align:center\"><span class=pageNumber></span> / <span class=totalPages></span></div>',margin:{top:'12mm',bottom:'14mm',left:'12mm',right:'12mm'}});await b.close();})();"
    open('/tmp/ck/r.js', 'w').write(js)
    subprocess.run(['node', '/tmp/ck/r.js', f'file:///tmp/ck/{t}/report.html', f'/tmp/ck/{t}/report.pdf'], check=True)
    rep = fitz.open(f'/tmp/ck/{t}/report.pdf'); nrep = rep.page_count
    ff, fo = pkg3.stamp_font()
    for i, p in enumerate(ev):
        txt = f'पुरावा पृ. {i + 1}'
        r = p.rect; w = fo.text_length(txt, 9)
        p.insert_text((r.width - w - 20, r.height - 8), txt, fontsize=9, fontname='pkgstamp', fontfile=ff)
    toc = [[1, 'टिपण / तक्ते', 1], [1, 'पुरावा (मूळ पाने)', nrep + 1]] + [[min(l, 2) + 1, ti, pg + nrep] for l, ti, pg in ev.get_toc()]
    rep.insert_pdf(ev); rep.set_toc(toc); clean_pdf(rep)
    out = f'/tmp/ck/out/{NAMES[t]}.pdf'
    rep.save(out, garbage=4, deflate=True)
    print(t, nrep, rep.page_count, out)


import os
os.makedirs('/tmp/ck/out', exist_ok=True)
for t in sys.argv[1:] or ['T2', 'T3', 'T4', 'T5']:
    build(t)
