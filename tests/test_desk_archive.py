"""tools/desk_archive.py — place / verify / restore / rows round trip on a throw-away repo with a bare origin."""
import base64, json, os, subprocess, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "desk_archive.py")
MiB = 1024 * 1024
NAME = "प्रस्ताव CR 9/मूळ.pdf"          # "/" -> "_", Devanagari kept


def sh(*a, cwd=None):
    r = subprocess.run(list(a), cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def tool(repo, *a):
    return subprocess.run([sys.executable, TOOL, "--repo", str(repo), *a], capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    origin, rp = tmp_path / "origin.git", tmp_path / "repo"
    sh("git", "init", "-q", "--bare", "-b", "main", str(origin))
    sh("git", "clone", "-q", str(origin), str(rp))
    for k, v in (("user.email", "t@t"), ("user.name", "t")):
        sh("git", "config", k, v, cwd=rp)
    sh("git", "checkout", "-q", "-b", "main", cwd=rp)
    (rp / "cases" / "desk-3").mkdir(parents=True)
    (rp / "cases" / "desk-3" / "proposal.pdf").write_bytes(b"%PDF-1.4 committed proposal")
    sh("git", "add", "-A", cwd=rp); sh("git", "commit", "-q", "-m", "init", cwd=rp); sh("git", "push", "-q", "-u", "origin", "main", cwd=rp)
    return rp


def place(repo, *a):
    r = tool(repo, "place", *a)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_round_trip_split_reuse(repo, tmp_path):
    small = tmp_path / "a.pdf"; small.write_bytes(b"%PDF-1.4 small " + os.urandom(1000))
    big = tmp_path / "big.docx"; big.write_bytes(os.urandom(46 * MiB))        # > 45 MiB -> 2 parts
    dup = tmp_path / "dup.pdf"; dup.write_bytes(b"%PDF-1.4 committed proposal")  # same bytes as a committed file

    a = place(repo, "7", "11", str(small), "--name", NAME)
    assert a["repo_path"] == "cases/desk-7/files/11__प्रस्ताव CR 9_मूळ.pdf" and a["repo_parts"] is None
    assert not a["reused"] and a["add"] == [a["repo_path"]] and a["repo_size"] == small.stat().st_size

    b = place(repo, "7", "13", str(big))
    assert b["repo_path"] is None and b["repo_parts"] == [f"cases/desk-7/files/13__big.docx.part0{k}" for k in (1, 2)]
    assert (repo / b["repo_parts"][0]).stat().st_size == 45 * MiB

    c = place(repo, "7", "15", str(dup))                      # committed in another case -> reused, no copy
    assert c["reused"] and c["repo_path"] == "cases/desk-3/proposal.pdf" and c["add"] == []
    d = place(repo, "7", "17", str(big), "--name", "other.docx")   # same bytes as row 13 (not committed yet) -> reused
    assert d["reused"] and d["repo_parts"] == b["repo_parts"]
    assert not (repo / "cases/desk-7/files/17__other.docx.part01").exists()

    placed = {"11": a, "13": b, "15": c}
    pj = tmp_path / "placed.json"; pj.write_text(json.dumps(placed, ensure_ascii=False), encoding="utf-8")
    r = tool(repo, "verify", str(pj))
    assert r.returncode == 1 and "not on origin/main" in r.stdout        # not pushed yet
    sh("git", "add", "cases/desk-7", cwd=repo); sh("git", "commit", "-q", "-m", "archive", cwd=repo)
    sh("git", "push", "-q", cwd=repo)
    r = tool(repo, "verify", str(pj))
    assert r.returncode == 0 and r.stdout.strip() == "VERIFY OK 3", r.stdout + r.stderr

    r = tool(repo, "rows", "archive", str(pj), "--now", "2026-12-10T00:00:00+00:00", "--versions", '{"13": 4}')
    w = {e["doc_id"]: e for e in json.loads(r.stdout)}
    assert w["13"]["data"] == {"repo_path": None, "repo_parts": b["repo_parts"], "repo_sha256": b["repo_sha256"],
                               "repo_size": 46 * MiB, "archived_at": "2026-12-10T00:00:00+00:00"}
    assert w["13"]["if_version"] == 4 and "if_version" not in w["11"] and w["11"]["op"] == "update"

    # restore: big (split, docx -> base64 parts with a per-row stem), small PDF (one asset)
    row = {"id": 13, "case_id": 7, "kind": "note_letter", "original_name": "big.docx", **{k: b[k] for k in
           ("repo_path", "repo_parts", "repo_sha256", "repo_size")}}
    sync = tmp_path / "sync13"
    r = tool(repo, "restore", json.dumps(row), str(tmp_path / "r13"), "--sync", str(sync))
    assert r.returncode == 0, r.stderr
    out = r.stdout.strip()
    assert out == str(tmp_path / "r13" / "big.docx") and open(out, "rb").read() == big.read_bytes()
    plan = json.load(open(sync / "restore.json"))
    assert plan["store"] == "asset_parts" and all(os.path.basename(p).startswith("restore_7__f13.b64.") for p in plan["paths"])
    assert b"".join(base64.b64decode(open(p).read()) for p in plan["paths"]) == big.read_bytes()
    ids = {os.path.basename(p): f"id{n}" for n, p in enumerate(plan["paths"])}
    ap = tmp_path / "assets.json"; ap.write_text(json.dumps(ids), encoding="utf-8")
    r = tool(repo, "rows", "restore", str(sync), "--assets", str(ap), "--now", "T", "--request-version", "2")
    rowu, req = json.loads(r.stdout)
    assert rowu["data"] == {"asset_id": None, "asset_parts": list(ids.values()), "storage_path": f"asset-parts:{len(ids)}",
                            "cached_at": "T", "evicted_at": None} and rowu["doc_id"] == "13"
    assert req == {"op": "update", "collection": "file_requests", "doc_id": "13",
                   "data": {"state": "done", "done_at": "T", "reason": None}, "if_version": 2}

    row11 = {"id": 11, "case_id": 7, "original_name": NAME, **{k: a[k] for k in ("repo_path", "repo_parts", "repo_sha256", "repo_size")}}
    r = tool(repo, "restore", json.dumps(row11), str(tmp_path / "r11"), "--sync", str(tmp_path / "s11"))
    assert r.returncode == 0 and open(r.stdout.strip(), "rb").read() == small.read_bytes()
    assert json.load(open(tmp_path / "s11" / "restore.json"))["store"] == "asset"

    # a wrong sha -> refused (request failed)
    bad = dict(row11, repo_sha256="0" * 64)
    r = tool(repo, "restore", json.dumps(bad), str(tmp_path / "rb"))
    assert r.returncode == 1 and "mismatch" in r.stderr
    r = tool(repo, "rows", "failed", "11", "--now", "T")
    assert json.loads(r.stdout)[0]["data"] == {"state": "failed", "done_at": "T",
                                               "reason": "फाइल रेपोमध्ये मिळाली नाही — कृपया मालकांना कळवावे."}


def test_restore_parts_do_not_collide(repo, tmp_path):
    """Two rows of one case and kind restored into one sync dir's parts folder keep separate part files."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from desk_sync import split_b64
    f1, f2 = tmp_path / "1.docx", tmp_path / "2.docx"
    f1.write_bytes(b"one"); f2.write_bytes(b"two")
    pd = tmp_path / "parts"
    p1 = split_b64(str(f1), 7, "study", str(pd), stem="restore_7__f21")
    p2 = split_b64(str(f2), 7, "study", str(pd), stem="restore_7__f23")
    assert all(os.path.exists(p) for p in p1 + p2) and set(p1).isdisjoint(p2)
    assert [os.path.basename(p) for p in split_b64(str(f1), 7, "study", str(pd))] == ["7__study.b64.0.txt"]   # default kept


def test_safe_name_and_overwrite_guard(repo, tmp_path):
    f = tmp_path / "x.pdf"; f.write_bytes(b"x1")
    a = place(repo, "8", "5", str(f), "--name", "अ" * 120 + ".pdf")       # 360 bytes -> shortened
    base = os.path.basename(a["repo_path"])
    assert base.endswith(".pdf") and len(base.encode()) <= 255 and "~" in base
    g = tmp_path / "y.pdf"; g.write_bytes(b"other bytes")
    r = tool(repo, "place", "8", "5", str(g), "--name", "अ" * 120 + ".pdf")
    assert r.returncode == 1 and "not overwritten" in r.stderr


def test_place_run_and_finish(repo, tmp_path):
    """A run's finish: plan.json + writes.json of desk_publish -> files in the repo -> archive fields in the batch."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from desk_sync import split_b64
    sync = tmp_path / "sync"; sync.mkdir()
    pdf = tmp_path / "pkg.pdf"; pdf.write_bytes(b"%PDF-1.4 package " + os.urandom(500))
    docx = tmp_path / "CR9_Study.docx"; docx.write_bytes(os.urandom(3000))
    spec = tmp_path / "spec.json"; spec.write_bytes(b"%PDF-1.4 committed proposal")   # same bytes as a committed file
    parts = split_b64(str(docx), 9, "r5_01_study_v1", str(sync / "parts"))
    sparts = split_b64(str(spec), 9, "r5_02_spec_v1", str(sync / "parts"))
    plan = {"case_id": 9, "run_id": "5", "rows": [
        {"kind": "package_pdf", "name": "मूळ प्रस्ताव.pdf", "version": 1, "store": "asset", "paths": [str(pdf)]},
        {"kind": "study", "name": docx.name, "version": 1, "store": "asset_parts", "paths": parts},
        {"kind": "spec", "name": "spec.json", "version": 1, "store": "asset_parts", "paths": sparts}]}
    json.dump(plan, open(sync / "plan.json", "w", encoding="utf-8"), ensure_ascii=False)
    writes = [{"op": "set", "collection": "case_files", "doc_id": str(i), "data": {"id": i}} for i in (21, 23, 25)]
    json.dump(writes, open(sync / "writes.json", "w"))
    r = tool(repo, "place-run", "9", str(sync))
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["cases/desk-9/files/21__मूळ प्रस्ताव.pdf", "cases/desk-9/files/23__CR9_Study.docx"]
    assert (repo / "cases/desk-9/files/23__CR9_Study.docx").read_bytes() == docx.read_bytes()
    arch = json.load(open(sync / "archive.json", encoding="utf-8"))
    assert arch[2]["reused"] and arch[2]["repo_path"] == "cases/desk-3/proposal.pdf"
    sh("git", "add", "cases/desk-9", cwd=repo); sh("git", "commit", "-q", "-m", "run 5", cwd=repo); sh("git", "push", "-q", cwd=repo)
    r = tool(repo, "verify", str(sync / "archive.json"))
    assert r.stdout.strip() == "VERIFY OK 3", r.stdout + r.stderr
    # a renumbered batch (ids 27, 29, 31) keeps the committed files, matched by position
    json.dump([dict(w, doc_id=str(int(w["doc_id"]) + 6)) for w in writes], open(sync / "writes.json", "w"))
    r = tool(repo, "rows", "finish", str(sync), "--now", "T")
    assert r.returncode == 0, r.stderr
    got = json.load(open(sync / "writes.json", encoding="utf-8"))
    assert got[1]["doc_id"] == "29" and got[1]["data"]["repo_path"] == "cases/desk-9/files/23__CR9_Study.docx"
    assert got[1]["data"]["repo_sha256"] == arch[1]["repo_sha256"] and got[1]["data"]["archived_at"] == "T"
    assert got[0]["data"]["repo_size"] == pdf.stat().st_size and got[2]["data"]["repo_parts"] is None
