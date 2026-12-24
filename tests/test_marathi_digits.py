"""INSTRUCTIONS §4.54 (Abhi 22.12.2026): note 14 pt / 1.5 lines; Marathi digits in Marathi text, English digits in English."""
import os, subprocess, sys, tempfile

import docx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "samples", "specs", "WP35697_2026_parawise_GP-letter.json")


def test_note_size_spacing_and_digits():
    env = dict(os.environ); env.pop("LJ_ASCII_DIGITS", None)
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_note_letter.py"), SPEC, d, "D", "--no-lint"],
                           capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        doc = docx.Document(os.path.join(d, "D_Note_and_Letter.docx"))
        paras = [p for p in doc.paragraphs if p.text.strip()]
        body = [p for p in paras if p.text[:1] in "२३४" and "\t" in p.text]
        assert body, "numbered note paras print Marathi digits"
        assert any(r.font.size and r.font.size.pt == 14 for r in body[0].runs)
        assert abs(body[0].paragraph_format.line_spacing - 1.5) < 0.01
        text = "\n".join(p.text for p in paras)
        assert "रिट याचिका क्र. ३५६९७/२०२६" in text
        assert "०२२-२२७९३२३०" in "".join(p.text for s in doc.sections for p in s.header.paragraphs) + text


def test_note_szcs_and_sub_letters():
    """§4.54 (ई) / §4.55 (24.12.2026): Marathi runs carry w:szCs 28 (14 pt); sub-points print (अ), (ब) … in order."""
    from docx.oxml.ns import qn
    env = dict(os.environ); env.pop("LJ_ASCII_DIGITS", None)
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_note_letter.py"), SPEC, d, "S", "--no-lint"],
                           capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        doc = docx.Document(os.path.join(d, "S_Note_and_Letter.docx"))
        body = [p for p in doc.paragraphs if p.text[:2] == "२."]
        szcs = body[0].runs[0]._element.rPr.find(qn("w:szCs"))
        assert szcs is not None and szcs.get(qn("w:val")) == "28"
        subs = [p.text.split("\t")[0] for p in doc.paragraphs if p.text.startswith("(") and "\t" in p.text[:6]]
        assert subs and subs[0] == "(अ)"
        if len(subs) > 1 and subs[1] != "(अ)":
            assert subs[1] == "(ब)"
