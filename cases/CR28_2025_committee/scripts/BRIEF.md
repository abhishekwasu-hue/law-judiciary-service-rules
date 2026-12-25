# Committee-kit brief (Law & Judiciary Dept, Maharashtra; file संकिर्ण-2025/143/प्र.क्र.28/का.6)

Context: Govt constituted a committee (GR संकिर्ण-2025/प्र.क्र.28/का.6, dt 17.12.2026; /tmp/claude-0/kit/committee_gr.pdf) to study the
demand of non-judicial staff of district & subordinate courts for 6th-Pay-Commission pay scales at par with Bombay High Court
staff, and the report of the HC Special Committee (Justices S.V. Kotwal & N.J. Jamadar, dt 30.01.2025). Terms of reference:
(अ) study demand + report; (ब) effect on pay/service matters of OTHER EQUIVALENT STATE GOVT CADRES; (क) financial implications;
(ड) recommendations. Abhi (Section Officer, Desk-6) must give the committee supporting material.

ABSOLUTE RULE (Abhi): every figure, statement and conclusion must carry its source reference (document, date, page / para /
Sr. No.). Nothing from memory, nothing guessed, no own opinion. If a fact is not in an available official source, do not fill
it: list it under "gaps" with what document would contain it. Official sources only (GRs, rules, gazette, court sites
api.sci.gov.in / bombayhighcourt.nic.in, HC letters, the file). Read scanned pages as images (pymupdf get_pixmap) before quoting.

Material available:
- /tmp/cr28/corr.pdf (261 pp, file correspondence; OCR text /tmp/cr28/o/<page>.txt, poor quality — verify on image):
  p2-4 HC letter 31.01.2025; p5-11 Special Committee report incl. minutes (p8-9); p12-22 associations' representation
  26.02.2024; p23-32 associations' demand charts (court-wise); p54-55 HC letter 08.09.2026; p219-240 MCS (Revised Pay) Rules
  2009 & 2019 extracts (2009 Annex-III entry pay p.~223-225; 2019 Annexure-I concordance p.232-233; pay matrix p.234-240);
  p241-252 HC-staff pay GRs 2021-2023; p253-256 GR 01.09.2023 outsourcing.
- /home/claude/law-judiciary-service-rules/cases/desk-23/files/171__Special_Committee_Report_pay_scales.pdf = Annexure 'A'
  of the report (25 pp, scanned SIDEWAYS: rotate 270 deg to read): for each post & court — current 6th-pay scale, associations'
  demand, Registry-recommended scale, justification.
- /tmp/ck/labh_rows_180.json, /tmp/ck/payscales.csv, /tmp/ck/groups.csv: earlier working tables (NOT authoritative — re-verify
  every figure against the source page before use).
- HC staff GRs: repo pdf/gr/202204191549468012.pdf, 202204191851066912.pdf, 202301111807499612.pdf, 202501101845352212.pdf.
- Repo text cache: `python3 tools/gr_text.py grep <regex>` / `show <pdf> <page>` (run from repo root); docs/gr_study/.
- Inter-state research: repo docs/research/hc_subordinate_pay_parity_2026/ (tables/*.json, proof_index/*.json, merged PDF).
- Web: allowed for official sources (curl first; else WebFetch). archive.org mirror of gr.maharashtra.gov.in works:
  https://archive.org/advancedsearch.php?q=identifier:in.gov.maharashtra.gr.<YYYYMMDD>*+AND+subject:<Dept>&fl[]=identifier&fl[]=description&rows=100&output=json
  and https://archive.org/download/in.gov.maharashtra.gr.<code>/<code>.pdf . SC judgments: https://api.sci.gov.in/jonew/judis/<n>.pdf
  (IDs roughly chronological within a year; probe the first page "DATE OF JUDGMENT").

OUTPUT (write ONLY in your folder /tmp/ck/<TASK>/): 
1. result.json:
{"title_mr": "...", "intro_mr": ["short lines, each ending with its reference in brackets"],
 "tables": [{"caption_mr": "...", "columns": ["...", ..., "संदर्भ"], "rows": [[...]], "notes_mr": ["..."]}],
 "findings_mr": ["fact-only summary lines, each with reference"], "gaps_mr": ["what is not available + which document would have it"],
 "sources": [{"id": "S1", "title": "...", "date": "...", "url_or_path": "...", "pages_used": "..."}]}
 Marathi text; English names / case titles may stay English. Every table row's last column "संदर्भ" = "S<n>, पृ./परि./अ.क्र. ...".
2. Any official documents you download -> /tmp/ck/<TASK>/docs/ (official copies only), plus evidence.pdf: only the source pages
   you used, with yellow highlights on the used lines (see /tmp/rs/PROOF_BRIEF.md for the method; tools/highlight.py), one
   bookmark per document. In result.json give, for each source, "evidence_pages" = page numbers inside evidence.pdf.
Reply in max 8 lines: what was produced, row counts, gaps.
