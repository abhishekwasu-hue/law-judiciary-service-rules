# PROOF_BRIEF — evidence PDF for one State's comparison table

Goal: Abhi (Section Officer, L&J Dept, Maharashtra) must send his seniors PROOF of every pay figure in the comparative
report. For your STATE build ONE compact evidence PDF that contains only the pages that prove the figures — not whole
documents.

Input: /tmp/rs/t3/<STATE>.json (rows: post_hc_mr/hc, post_dc_mr/dc, state_emp_mr, q1/q2 basis, sources). Documents
already saved: /tmp/rs/docs/<STATE folder>/ (and the paths named in the JSON `equivalence_basis` / sources). You may
download an official copy (gov.in / nic.in / court site) of a document that is cited but not saved; if a figure's
document cannot be obtained, list it in the index as "मूळ प्रत जोडलेली नाही" with its URL (do not invent).

Output (write ONLY these; work files in /tmp/rs/proof/work_<STATE>/):
1. /tmp/rs/proof/<STATE>.pdf
   - For each source document used: its first page (title / notification no. / date) + ONLY the pages that carry a
     figure (level / pay / scale) used in the table, the HC–subordinate equivalence, or the Q1/Q2 basis (court order
     para, Government order para). Keep pages in document order, documents in this order: HC pay document(s),
     subordinate-court pay document(s), State Government employee pay document(s), concordance / pay-matrix pages
     (only the rows used), court orders / Government orders for Q1/Q2.
   - YELLOW highlight on the exact lines that carry each used figure / post (pymupdf add_highlight_annot on the text
     layer: page.search_for; for scanned pages use rectangles found by OCR: `python3
     /home/claude/law-judiciary-service-rules/tools/highlight.py <pdf> marks.json` — read tools/highlight.py docstring;
     tesseract eng/hin/mar/tam etc. as available). No other marks, no added text on document pages.
   - One bookmark per document ("<document name, no., date>") and a page-number stamp is NOT needed.
   - Keep the PDF small (< 15 MB): rasterised scans at 150 dpi max if you must re-save.
2. /tmp/rs/proof/<STATE>_index.json:
   {"state_mr": "...", "docs": [{"title": "<doc name, no., date>", "url": "<official URL>", "orig_pages": "3,7-8",
     "proof_pages": "2-4"}],
    "rows": [{"n": 1, "hc_ref": "<doc short name> पृ. <proof page>", "dc_ref": "...", "state_ref": "..."}],
    "q1_ref": "...", "q2_ref": "..."}
   proof page = page number inside /tmp/rs/proof/<STATE>.pdf. Every table row must have hc_ref and dc_ref.

Check: open the result PDF, view every highlighted page as an image (pymupdf get_pixmap, dpi 60–80) and confirm the
highlight sits on the right figure. Report in 5 lines: pages, size, any row whose proof is missing.
