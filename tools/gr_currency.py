#!/usr/bin/env python3
"""gr_currency.py — is a GR still in force? (INSTRUCTIONS §4.51, Abhi 09.12.2026)

usage:
  python3 tools/gr_currency.py <date> [<number fragment>] [...]      e.g.  17.07.2025  अकंपा-1225
  python3 tools/gr_currency.py --pdf pdf/gr/202507171234567890.pdf     (date / number read from the GR's first page)

For each GR it prints:
  1. the verified status in pdf/gad-gramaditya/SUPERSESSION.tsv (with the later GR's own words, file, page);
  2. every place in the text cache (text/**/*.txt, all repo GRs) where a clause with अधिक्रमित / रद्द / निरसित /
     मागे घेण्यात / सुधारणा / शुद्धिपत्रक / supersede / cancel mentions this GR's date (or number) — later GRs that may
     supersede or amend it (date-coincidence hits must be read before relying on them);
  3. the newest GRs in the repo on the same subject words (when --subject is given).
Exit code 1 when any superseded / cancelled / amended evidence is found, so drafting stops to check.

A GR with no hit is NOT proved to be in force: the repo may not hold the later GR. Before quoting, also search the
department's later GRs (tools/gr_request.py `search <GR date> <today> <subject words>` / `dept …`).
"""
import argparse, csv, glob, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEV = str.maketrans('०१२३४५६७८९', '0123456789')
MON = {'जानेवारी': 1, 'फेब्रुवारी': 2, 'मार्च': 3, 'एप्रिल': 4, 'मे': 5, 'जून': 6, 'जुलै': 7, 'ऑगस्ट': 8,
       'सप्टेंबर': 9, 'ऑक्टोबर': 10, 'नोव्हेंबर': 11, 'डिसेंबर': 12}
KEY = re.compile(r'अधिक्रमि|अधिक्रमी|रद्द|निरसि|मागे घे|सुधारणा करण्यात|शुद्धिपत्रक|शुध्दीपत्रक|supersed|withdraw|cancel', re.I)
STRONG = re.compile(r'अधिक्रमि|अधिक्रमी|रद्द|निरसि|मागे घे|supersed|cancel', re.I)


def N(s):
    return unicodedata.normalize('NFC', s).translate(DEV)


def dates_in(s):
    s = N(s); out = set()
    for d, m, y in re.findall(r'(\d{1,2})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{2,4})', s):
        y = int(y); y = y + 1900 if 30 < y < 100 else (y + 2000 if y < 100 else y)
        if 1 <= int(m) <= 12 and 1 <= int(d) <= 31:
            out.add((int(d), int(m), y))
    for d, mn, y in re.findall(r'(\d{1,2})\s+([^\s,0-9]+?)\s*,?\s*(\d{4})', s):
        if mn in MON:
            out.add((int(d), MON[mn], int(y)))
    return out


def check(date, numfrag, subject):
    target = dates_in(date) if date else set()
    found = False
    print(f'== GR {date or ""} {numfrag or ""}')
    # 1. verified table
    sup = os.path.join(ROOT, 'pdf/gad-gramaditya/SUPERSESSION.tsv')
    seen = set()
    if os.path.exists(sup):
        for r in csv.DictReader(open(sup, encoding='utf-8'), delimiter='\t'):
            g = r['grd']
            if (target and target & dates_in(g)) or (numfrag and N(numfrag) in N(g)):
                kk = (r['status'], r['evidence_file'], r['evidence_page'])
                if kk in seen:
                    continue
                seen.add(kk); found = True
                print(f"  [तपासलेले] {r['status']} — नंतरचा GR: {r['by_grd'][:90]} | {r['evidence_file']} पृ.{r['evidence_page']}\n"
                      f"     “{r['evidence_quote'][:250]}”")
    # 2. text cache scan
    for t in glob.glob(os.path.join(ROOT, 'text/**/*.txt'), recursive=True):
        T = N(open(t, encoding='utf-8', errors='ignore').read())
        pages = re.split(r'=== पृ\. (\d+) \(\w+\) ===', T)
        for k in range(1, len(pages), 2):
            body = pages[k + 1]
            for m in KEY.finditer(body):
                w = body[max(0, m.start() - 450):m.end() + 250]
                hit = (target and target & dates_in(w)) or (numfrag and N(numfrag) in w)
                if not hit:
                    continue
                pdf = 'pdf/' + os.path.relpath(t, os.path.join(ROOT, 'text'))[:-4] + '.pdf'
                own = target and target & dates_in(body[:400]) and k == 1  # the GR's own first page
                if own:
                    continue
                kind = 'अधिक्रमण/रद्द?' if STRONG.search(m.group(0)) else 'सुधारणा?'
                found = True
                print(f"  [{kind}] {pdf} पृ.{pages[k]}: …{re.sub(r'\s+', ' ', w)[:300]}…")
                break
    if subject:
        print('  -- याच विषयावरील repo मधील GR (नवीनतम आधी):')
        inv = os.path.join(ROOT, 'docs/GR_INVENTORY.tsv')
        rows = [r for r in csv.DictReader(open(inv, encoding='utf-8'), delimiter='\t')
                if all(w in r['title'] for w in subject.split())]
        def key(r):
            d = dates_in(r['date'])
            return max(d, key=lambda x: (x[2], x[1], x[0])) if d else (0, 0, 0)
        for r in sorted(rows, key=lambda r: (key(r)[2], key(r)[1], key(r)[0]), reverse=True)[:10]:
            print(f"     {r['date']} {r['number'][:40]} — {r['title'][:90]} ({r['path']})")
    if not found:
        print('  repo मध्ये अधिक्रमण / सुधारणेचा पुरावा नाही — लागू असल्याचे सिद्ध नाही: विभागाचे नंतरचे GR शोधा (gr_request.py search).')
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('date', nargs='?'); ap.add_argument('number', nargs='?')
    ap.add_argument('--pdf'); ap.add_argument('--subject', help='subject words to list newer GRs on the same subject')
    a = ap.parse_args()
    date, num = a.date, a.number
    if a.pdf:
        import pymupdf
        t = N(pymupdf.open(a.pdf)[0].get_text())
        ds = sorted(dates_in(t), key=lambda x: (x[2], x[1], x[0]))
        date = date or (f'{ds[-1][0]:02d}.{ds[-1][1]:02d}.{ds[-1][2]}' if ds else None)
    if not date and not num:
        ap.error('date or number or --pdf required')
    sys.exit(1 if check(date, num, a.subject) else 0)


if __name__ == '__main__':
    main()
