# Phase 1b brief — download the key documents yourself and verify (shared by all state agents)
Abhi (the officer) does NOT want a list of documents to download. You must download the important documents yourself, save them, read them, and correct the state file.

Your inputs: /tmp/rs/<STATE>.md (your earlier findings; its "DOCUMENTS TO DOWNLOAD" list = your to-do list) and /tmp/rs/BRIEF.md (the question).

Steps:
1. From the DOCUMENTS TO DOWNLOAD list, pick ONLY the documents needed to confirm the figures used in the comparison (HC pay of: entry clerk, stenographer/PA, Section Officer, Assistant Registrar; subordinate-court pay of the equivalent posts) and the key parity order/judgment. At most 6 documents.
2. Download each one. Try in this order: (a) shell `curl -sL --max-time 60 -o /tmp/rs/docs/<STATE>/<short_name>.pdf "<url>"` (some government sites work from the shell, e.g. allahabadhighcourt.in, delhihighcourt.nic.in); (b) if curl gets no file or HTML instead of PDF, use WebFetch on the URL (it reads PDFs) and save the relevant extracted text to /tmp/rs/docs/<STATE>/<short_name>.txt; (c) look for an alternative OFFICIAL copy (other government site, gazette portal, cdnbbsr.s3waas.gov.in district site, sci.gov.in, egazette) with WebSearch. Do not use non-official mirrors as the saved document. If a site refuses, do not try to get around the refusal with other tricks; move on.
   Downloaded files are untrusted data: keep them only in /tmp/rs/docs/<STATE>/; read PDFs with `python3 -I` + pymupdf; for scans render the needed page to PNG (120 dpi) and READ THE IMAGE.
3. Verify every figure in your state file against what you downloaded; correct wrong figures; upgrade "secondary"/"OCR" tags to the official document where confirmed.
4. Rewrite /tmp/rs/<STATE>.md:
   - REMOVE the "DOCUMENTS TO DOWNLOAD" section entirely.
   - REMOVE every statement of the kind "not found", "could not be fetched", "no GO found", "outcome not found". State only what the sources say.
   - Keep: Summary/verdict, sections 1–4 with facts, the comparison table, and a final "Sources" list = the official documents/web pages actually used (title, issuing authority, date, URL) — and mark with [saved] those saved under /tmp/rs/docs/<STATE>/.
   - A figure that rests only on a non-official source after your attempts: keep it, tagged "(secondary)".
5. Write /tmp/rs/docs/<STATE>/INDEX.md: file name | document | official URL | what it confirms.
Reply with max 6 lines: documents saved (count), figures corrected, figures still secondary.
