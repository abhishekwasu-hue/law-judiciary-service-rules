# Round 3 brief — comparative tables in 7th-pay-matrix terms (one agent per State)
PURPOSE (Abhi, Law & Judiciary Dept, Maharashtra): In Maharashtra the High Court (HC) staff pay scales were raised (L&J GRs 19.04.2022 x2, 11.01.2023) ABOVE the State Government employees' scales; subordinate (district) court staff remain on the State Government employees' scales (MCS Revised Pay Rules). Subordinate staff demand the HC scales on "equal pay for equal work". Survey question for each State:
  Q1. Is the HC staff pay in that State HIGHER than the pay of the State Government employees in equivalent posts (i.e. has the HC pay been raised above the general State scales, e.g. Secretariat pattern / Central scales / special HC rules)? Prove it with figures.
  Q2. If yes, has the subordinate (district) court staff pay been RAISED to the HC level (fully / for some cadres / not), and by what instrument (GO, rule, court order) and date?
DELIVERABLE: /tmp/rs/t3/<STATE>.json (UTF-8), exactly:
{"state": "<English>", "state_mr": "<Marathi name>",
 "matrix_note_mr": "<one Marathi line: which 7th-pay matrix / pay structure the figures are in, e.g. 'केंद्रीय 7 वा वेतन आयोग मॅट्रिक्स' / 'राजस्थान वेतन मॅट्रिक्स 2017' / 'केरळ 11 वा वेतन पुनरीक्षण — वेतनश्रेणी (मॅट्रिक्स नाही)'>",
 "rows": [ {"post_hc_mr": "<HC post in Marathi>", "hc": "<level + entry pay, e.g. 'स्तर 7 (44,900)' or 'S-20 (56,100)'; for States without a matrix the revised scale 'रु. 39,300–83,000'>",
            "post_dc_mr": "<equivalent subordinate-court post in Marathi>", "dc": "<same format>",
            "state_emp_mr": "<equivalent State Government employee post + figure, ONLY if a source gives it, else ''>",
            "result_mr": "उच्च न्यायालय जास्त | समान | दुय्यम न्यायालय जास्त",
            "equivalence_basis": "<short: which source pairs these posts, or 'cadre position'>"} ... ],
 "q1": {"answer_mr": "होय | नाही | अंशतः", "basis_mr": "<1-2 Marathi sentences with the figures / instrument>"},
 "q2": {"answer_mr": "होय | नाही | अंशतः", "basis_mr": "<1-2 Marathi sentences: instrument, date, which cadres>"},
 "sources": ["<title — URL>", ...]}
RULES:
- As MANY posts as the sources allow (entry clerk, senior clerk/assistant, head clerk, superintendent/section officer, assistant registrar/registrar, stenographer grades/PA/PS, typist, driver, bailiff/process server, peon/group D …).
- Figures in 7th-pay terms ONLY (no grade pay in the output). Where a source gives only 6th-pay grade pay, convert with the State's OFFICIAL concordance (the State 7th-pay rules / GO table, e.g. UP GO 65/2016, MP 7th pay rules, Maharashtra MCS (Revised Pay) Rules 2019 Schedule) and say so in equivalence_basis; if no official concordance is available for that State, use the central 7th CPC concordance only for States on central-pattern levels.
- Facts only from official documents (your State folder /tmp/rs/docs/<STATE>/ already holds saved official documents; your earlier notes are in /tmp/rs/<STATE>.md). You may download more official documents (curl, else WebFetch; save into /tmp/rs/docs/<STATE>/). Read scans as images. Never guess; leave a row out rather than invent a figure.
- No "not found" statements anywhere in the JSON.
- Do not edit /tmp/rs/<STATE>.md or anything else; write only the JSON (and new docs under your docs folder).
Reply in max 5 lines: rows count, Q1 answer, Q2 answer.
