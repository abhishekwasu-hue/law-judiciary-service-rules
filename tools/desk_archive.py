#!/usr/bin/env python3
"""desk_archive.py — the repo is the archive of the प्रस्ताव कक्ष page's files; page assets are only a short cache
(Abhi, 10.12.2026: "आर्टिफॅक्ट्समधला डाटा रेपोमध्ये शिफ्ट करा …"; docs/DESK_WORKER.md §5b / §5c; the binding page /
worker / archive contract is dashboard-app/src/lib/artifact/README.md). Pure stdlib.

Repo layout: every case_files row's bytes at `cases/desk-<case_id>/files/<row id>__<safe name>` (safe name = original
name with "/", "\\" and control characters -> "_", Devanagari kept; shortened like engine_supabase.fs_name only when too
long for the disk). A file over 45 MiB is stored as `<path>.part01`, `.part02`, … (raw bytes, 45 MiB each). A file
byte-identical (sha256) to one already in the repo reuses that path: no second copy.

  [--repo DIR]  (any subcommand, first) the repo root; default = this tool's repo.

  place <case_id> <row_id> <file> [--name NAME]
       sha256 of <file>; an identical file already in the repo (git-tracked anywhere, or not yet committed under
       cases/desk-<case_id>/) -> its path is reused; else copy (split above 45 MiB). NAME = the row's original_name
       (default: the file's basename). Prints ONE JSON line:
       {"repo_path": str|null, "repo_parts": [..]|null, "repo_sha256": hex, "repo_size": bytes, "reused": bool,
        "add": [paths to git add]}  (add = [] when reused). A destination that exists with other bytes -> exit 1.
       The sha index (path -> size, mtime, sha256) is cached in <repo>/.git/desk_archive_sha.json; only repo files of
       the same size are hashed.
  place-run <case_id> <sync dir>
       A run's finish (DESK_WORKER §5c): after `desk_publish.py rows`, every case_files row of <sync>/plan.json +
       writes.json (same order) is placed as `place` does (a base64-parts row is decoded back to its exact bytes
       first; row id = the writes.json doc_id). Writes <sync>/archive.json [{pos, id, name, …place result}] and
       prints the paths to git add (JSON list).
  verify <json> [--ref REF] [--no-fetch]
       <json> = a file or inline JSON: one place result / case_files row, a list of them, or {row id: result}.
       `git fetch -q origin` (unless --no-fetch), then every repo_path / repo_parts entry must exist at
       REF (default origin/<current branch>) and the blob sizes must add up to repo_size. Prints "VERIFY OK n" or the
       missing / wrong paths and exits 1. Write the archive fields to a row ONLY after VERIFY OK.
  restore <json> <outdir> [--sync DIR]
       <json> = the case_files row (or a place result + "id"). Joins repo_parts (or reads repo_path), checks
       sha256 == repo_sha256 (and size == repo_size), writes <outdir>/<safe original_name> and prints that path.
       Mismatch / missing file -> exit 1 (request failed, §5b). With --sync DIR also the upload plan as desk_publish:
       a PDF <= 19 MiB = one asset (application/pdf), anything else = base64 text parts
       DIR/parts/restore_<case>__f<row id>.b64.<k>.txt (desk_sync.split_b64 with its own stem, so restores of one
       case / kind in parallel never collide) -> DIR/uploads.json [{path, kind, name, type}], DIR/uploads.txt and
       DIR/restore.json {row_id, case_id, store, paths}.
  rows archive <placed.json> [--versions V.json] [--now ISO]
       placed.json = {row id: place result} or [{"id": row id, …place result}]. Prints the ArtifactData batch entries
       [{op "update", collection "case_files", doc_id, data {repo_path, repo_parts, repo_sha256, repo_size,
       archived_at}, if_version?}] (V.json = {row id: version as read}; pinned when given).
  rows finish <sync dir> [--now ISO]
       After VERIFY OK of <sync>/archive.json: adds repo_path, repo_parts, repo_sha256, repo_size, archived_at to the
       data of every case_files `set` of <sync>/writes.json (in place, matched by position, so a batch renumbered by
       `desk_publish.py rows --first-id` keeps its committed files: run `rows finish` again after the renumber).
  rows restore <sync dir> --assets ASSETS.json [--versions V.json] [--request-version N] [--now ISO]
       ASSETS.json = {"<uploaded path or basename>": "<asset id>"}. Prints ONE batch: case_files/<id> update
       {asset_id, asset_parts null, storage_path "asset:<id>"} or {asset_id null, asset_parts [ids],
       storage_path "asset-parts:<n>"} + cached_at, evicted_at null; and file_requests/<id> update
       {state "done", done_at, reason null}. A missing asset id -> exit 1 (write nothing).
  rows processing <row_id> [--request-version N] [--now ISO]
       file_requests/<id> update {state "processing", processing_at} (the claim).
  rows failed <row_id> [--reason TEXT] [--request-version N] [--now ISO]
       file_requests/<id> update {state "failed", done_at, reason} (default reason:
       "फाइल रेपोमध्ये मिळाली नाही — कृपया मालकांना कळवावे.").
The worker never deletes an asset (eviction belongs to the page).
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from desk_sync import ASSET_MAX, split_b64  # noqa: E402  (same 19 MiB asset cap and part size as desk_publish)

ROOT = os.path.dirname(HERE)
PART = 45 * 1024 * 1024           # GitHub warns at 50 MiB a file and refuses 100 MiB
NAME_MAX = 200                    # bytes of the safe name (engine_supabase.FS_NAME_MAX); "<row>__" + ".partNN" fit in 255
INDEX = "desk_archive_sha.json"
FAIL_REASON = "फाइल रेपोमध्ये मिळाली नाही — कृपया मालकांना कळवावे."
BUF = 1024 * 1024


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def safe_name(name):
    s = "".join("_" if (c in "/\\" or ord(c) < 32 or ord(c) == 127) else c for c in str(name or "")).strip()
    if s in ("", ".", ".."):
        s = "file"
    if len(s.encode("utf-8")) <= NAME_MAX:
        return s
    stem, ext = os.path.splitext(s)
    if len(ext.encode("utf-8")) > 16:
        stem, ext = s, ""
    tag = "~" + hashlib.sha1(s.encode("utf-8")).hexdigest()[:6]
    room = NAME_MAX - len((tag + ext).encode("utf-8"))
    return stem.encode("utf-8")[:room].decode("utf-8", "ignore").rstrip() + tag + ext


def sha_of(paths):
    h, n = hashlib.sha256(), 0
    for p in paths:
        with open(p, "rb") as f:
            while True:
                b = f.read(BUF)
                if not b:
                    break
                h.update(b); n += len(b)
    return h.hexdigest(), n


def git(repo, *a, check=True):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True)
    if check and r.returncode:
        sys.exit(f"desk_archive: git {' '.join(a)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r


def _lines(b):
    return [x for x in b.decode("utf-8", "surrogateescape").split("\0") if x]


def candidates(repo, case_id):
    """Repo files that may hold an archived copy: git-tracked anywhere + not yet committed ones under this case's
    folder. Split sets (`X.part01`, `X.part02`, …) count as one candidate X -> [parts]."""
    files = _lines(git(repo, "ls-files", "-z").stdout)
    own = f"cases/desk-{case_id}/"
    files += _lines(git(repo, "ls-files", "-z", "-o", "--exclude-standard", "--", own).stdout)
    whole, split = [], {}
    for f in dict.fromkeys(files):
        base, dot, num = f.rpartition(".part")
        if dot and len(num) == 2 and num.isdigit():
            split.setdefault(base, []).append(f)
        else:
            whole.append(f)
    out = [(f, [f]) for f in whole]
    for base, parts in split.items():
        parts.sort()
        if parts == [f"{base}.part{i:02d}" for i in range(1, len(parts) + 1)]:
            out.append((base, parts))
    return out


def find_same(repo, case_id, sha, size):
    """(repo_path, repo_parts) of a repo file with these bytes, else None. Only files of the same size are hashed;
    their sha is cached in .git/desk_archive_sha.json (keyed by path, size, mtime)."""
    ip = os.path.join(repo, ".git", INDEX)
    try:
        cache = json.load(open(ip, encoding="utf-8"))
    except Exception:
        cache = {}
    hit, dirty = None, False
    for key, parts in candidates(repo, case_id):
        full = [os.path.join(repo, p) for p in parts]
        try:
            st = [os.stat(p) for p in full]
        except OSError:
            continue
        if sum(s.st_size for s in st) != size or any(not os.path.isfile(p) for p in full):
            continue
        stamp = [size, max(s.st_mtime_ns for s in st), len(parts)]
        c = cache.get(key)
        if not (isinstance(c, list) and c[:3] == stamp):
            c = stamp + [sha_of(full)[0]]
            cache[key] = c; dirty = True
        if c[3] == sha:
            hit = (key, parts)
            break
    if dirty and os.path.isdir(os.path.dirname(ip)):
        tmp = ip + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        os.replace(tmp, ip)
    if not hit:
        return None
    key, parts = hit
    return (key, None) if len(parts) == 1 and parts[0] == key else (None, parts)


def do_place(repo, cid, rid, src, name=None):
    """-> the place result dict (see `place`); exits on a refused destination."""
    if not os.path.isfile(src):
        sys.exit(f"desk_archive place: {src} not found")
    sha, size = sha_of([src])
    same = find_same(repo, cid, sha, size)
    if same:
        rp, parts = same
        return {"repo_path": rp, "repo_parts": parts, "repo_sha256": sha, "repo_size": size, "reused": True, "add": []}
    rel = f"cases/desk-{cid}/files/{rid}__{safe_name(name or os.path.basename(src))}"
    dst = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if size <= PART:
        if os.path.exists(dst):
            sys.exit(f"desk_archive place: {rel} exists with other bytes — not overwritten")
        shutil.copyfile(src, dst)
        rp, parts, add = rel, None, [rel]
    else:
        n = (size + PART - 1) // PART
        if n > 99:
            sys.exit("desk_archive place: more than 99 parts")
        parts = [f"{rel}.part{k:02d}" for k in range(1, n + 1)]
        bad = [p for p in parts + [rel] if os.path.exists(os.path.join(repo, p))]
        if bad:
            sys.exit(f"desk_archive place: {bad[0]} exists with other bytes — not overwritten")
        with open(src, "rb") as f:
            for p in parts:
                left = PART
                with open(os.path.join(repo, p), "wb") as o:
                    while left:
                        b = f.read(min(BUF, left))
                        if not b:
                            break
                        o.write(b); left -= len(b)
        rp, add = None, list(parts)
    if sha_of([os.path.join(repo, p) for p in add]) != (sha, size):
        for p in add:
            os.remove(os.path.join(repo, p))
        sys.exit("desk_archive place: copy does not match the source (removed)")
    return {"repo_path": rp, "repo_parts": parts, "repo_sha256": sha, "repo_size": size, "reused": False, "add": add}


def place(repo, argv):
    name = _opt(argv, "--name")
    if len(argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(do_place(repo, *argv, name=name), ensure_ascii=False))
    return 0


def place_run(repo, argv):
    """Every row of a desk_publish plan.json + writes.json (same order) -> placed in the repo; <sync>/archive.json."""
    import base64
    if len(argv) != 2:
        sys.exit(__doc__)
    cid, sync = argv[0], os.path.abspath(argv[1])
    pl = json.load(open(os.path.join(sync, "plan.json"), encoding="utf-8"))["rows"]
    ws = [w for w in json.load(open(os.path.join(sync, "writes.json"), encoding="utf-8"))
          if w.get("collection") == "case_files"]
    if len(pl) != len(ws):
        sys.exit(f"desk_archive place-run: plan.json has {len(pl)} rows, writes.json {len(ws)} — run desk_publish rows first")
    tmp = os.path.join(sync, "archive_src")
    os.makedirs(tmp, exist_ok=True)
    out, add = [], []
    for pos, (r, w) in enumerate(zip(pl, ws)):
        if r["store"] == "asset":
            src = r["paths"][0]
        else:   # base64 text parts -> the exact file bytes again
            src = os.path.join(tmp, f"{pos:02d}__{safe_name(r['name'])}")
            with open(src, "wb") as o:
                for p in r["paths"]:
                    o.write(base64.b64decode(open(p, encoding="ascii").read()))
        res = do_place(repo, cid, w["doc_id"], src, name=r["name"])
        out.append({"pos": pos, "id": w["doc_id"], "name": r["name"], **res})
        add += res["add"]
    json.dump(out, open(os.path.join(sync, "archive.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(add, ensure_ascii=False))
    return 0


def load_json(arg):
    if os.path.isfile(arg):
        return json.load(open(arg, encoding="utf-8"))
    return json.loads(arg)


def items(v):
    """[(row id or None, record)] from a record, a list of records or {row id: record}."""
    if isinstance(v, list):
        return [(r.get("id"), r) for r in v if isinstance(r, dict)]
    if isinstance(v, dict) and ("repo_sha256" in v or "repo_path" in v or "repo_parts" in v):
        return [(v.get("id"), v)]
    if isinstance(v, dict):
        return [(k, r) for k, r in v.items() if isinstance(r, dict)]
    return []


def paths_of(r):
    return list(r.get("repo_parts") or []) or ([r["repo_path"]] if r.get("repo_path") else [])


def verify(repo, argv):
    ref = None
    if "--ref" in argv:
        i = argv.index("--ref"); ref = argv[i + 1]; del argv[i:i + 2]
    fetch = "--no-fetch" not in argv
    argv = [a for a in argv if a != "--no-fetch"]
    if len(argv) != 1:
        sys.exit(__doc__)
    recs = items(load_json(argv[0]))
    if not recs:
        sys.exit("desk_archive verify: no record")
    if fetch:
        git(repo, "fetch", "-q", "origin")
    if not ref:
        br = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.decode().strip()
        ref = f"origin/{br}"
    bad, n = [], 0
    for rid, r in recs:
        ps = paths_of(r)
        if not ps:
            bad.append(f"{rid}: no repo_path / repo_parts"); continue
        total = 0
        for p in ps:
            s = git(repo, "cat-file", "-s", f"{ref}:{p}", check=False)
            if s.returncode:
                bad.append(f"{rid}: {p} not on {ref}"); total = None; break
            total += int(s.stdout.decode().strip())
        if total is not None and r.get("repo_size") is not None and total != int(r["repo_size"]):
            bad.append(f"{rid}: size on {ref} {total} != repo_size {r['repo_size']}")
        n += 1
    if bad:
        print("VERIFY FAIL\n" + "\n".join(bad))
        return 1
    print(f"VERIFY OK {n}")
    return 0


def restore(repo, argv):
    sync = None
    if "--sync" in argv:
        i = argv.index("--sync"); sync = argv[i + 1]; del argv[i:i + 2]
    if len(argv) != 2:
        sys.exit(__doc__)
    recs = items(load_json(argv[0]))
    if len(recs) != 1:
        sys.exit("desk_archive restore: give exactly one row")
    rid, r = recs[0]
    ps = paths_of(r)
    if not ps or not r.get("repo_sha256"):
        sys.exit("desk_archive restore: row has no repo_path / repo_parts / repo_sha256")
    full = [os.path.join(repo, p) for p in ps]
    miss = [p for p, f in zip(ps, full) if not os.path.isfile(f)]
    if miss:
        sys.exit(f"desk_archive restore: {miss[0]} not in the repo (git pull first)")
    sha, size = sha_of(full)
    if sha != r["repo_sha256"] or (r.get("repo_size") is not None and size != int(r["repo_size"])):
        sys.exit(f"desk_archive restore: sha256 / size mismatch ({sha}, {size})")
    base = os.path.basename(ps[0])
    if r.get("repo_parts"):
        base = base.rsplit(".part", 1)[0]
    if "__" in base and base.split("__", 1)[0].isdigit():
        base = base.split("__", 1)[1]
    name = safe_name(r.get("original_name") or base)
    out = os.path.abspath(argv[1])
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, name)
    with open(dst, "wb") as o:
        for f in full:
            with open(f, "rb") as i:
                shutil.copyfileobj(i, o, BUF)
    if sha_of([dst])[0] != sha:
        sys.exit("desk_archive restore: written file does not match")
    if sync:
        sync = os.path.abspath(sync)
        os.makedirs(sync, exist_ok=True)
        cid = r.get("case_id")
        if cid is None:
            cid = ps[0].split("/")[1][len("desk-"):] if ps[0].startswith("cases/desk-") else "x"
        if rid is None:
            rid = base_id(ps[0])
        kind = r.get("kind") or "file"
        if dst.lower().endswith(".pdf") and size <= ASSET_MAX:
            store, paths = "asset", [dst]
            ups = [{"path": dst, "kind": kind, "name": name, "type": "application/pdf"}]
        else:
            store = "asset_parts"
            paths = split_b64(dst, cid, kind, os.path.join(sync, "parts"), stem=f"restore_{cid}__f{rid}")
            ups = [{"path": q, "kind": kind, "name": name, "type": "text/plain"} for q in paths]
        json.dump(ups, open(os.path.join(sync, "uploads.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        with open(os.path.join(sync, "uploads.txt"), "w", encoding="utf-8") as f:
            f.write("".join(u["path"] + "\n" for u in ups))
        json.dump({"row_id": rid, "case_id": cid, "store": store, "paths": paths},
                  open(os.path.join(sync, "restore.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(dst)
    return 0


def base_id(p):
    b = os.path.basename(p)
    return b.split("__", 1)[0] if "__" in b else None


def _opt(argv, name):
    if name in argv:
        i = argv.index(name); v = argv[i + 1]; del argv[i:i + 2]
        return v
    return None


def _entry(coll, doc_id, data, version=None):
    e = {"op": "update", "collection": coll, "doc_id": str(doc_id), "data": data}
    if version is not None and str(version) != "":
        e["if_version"] = int(version) if str(version).isdigit() else version
    return e


def rows(argv):
    if not argv:
        sys.exit(__doc__)
    mode, argv = argv[0], argv[1:]
    now = _opt(argv, "--now") or now_iso()
    vers_p = _opt(argv, "--versions")
    vers = {str(k): v for k, v in (load_json(vers_p) if vers_p else {}).items()}
    req_v = _opt(argv, "--request-version")
    out = []
    if mode == "archive":
        if len(argv) != 1:
            sys.exit(__doc__)
        for rid, r in items(load_json(argv[0])):
            if rid is None or not r.get("repo_sha256") or not paths_of(r):
                sys.exit(f"desk_archive rows archive: incomplete record {rid}")
            data = {"repo_path": r.get("repo_path"), "repo_parts": r.get("repo_parts"), "repo_sha256": r["repo_sha256"],
                    "repo_size": int(r["repo_size"]), "archived_at": now}
            out.append(_entry("case_files", rid, data, vers.get(str(rid))))
    elif mode == "restore":
        assets_p = _opt(argv, "--assets")
        if len(argv) != 1 or not assets_p:
            sys.exit(__doc__)
        pl = json.load(open(os.path.join(argv[0], "restore.json"), encoding="utf-8"))
        ids = load_json(assets_p)
        got = []
        for p in pl["paths"]:
            v = ids.get(p) or ids.get(os.path.basename(p))
            if not v:
                sys.exit(f"desk_archive rows restore: no asset id for {os.path.basename(p)} — write nothing")
            got.append(str(v))
        rid = pl["row_id"]
        if pl["store"] == "asset":
            data = {"asset_id": got[0], "asset_parts": None, "storage_path": f"asset:{got[0]}"}
        else:
            data = {"asset_id": None, "asset_parts": got, "storage_path": f"asset-parts:{len(got)}"}
        data.update(cached_at=now, evicted_at=None)
        out.append(_entry("case_files", rid, data, vers.get(str(rid))))
        out.append(_entry("file_requests", rid, {"state": "done", "done_at": now, "reason": None}, req_v))
    elif mode == "finish":
        if len(argv) != 1:
            sys.exit(__doc__)
        sync = os.path.abspath(argv[0])
        wp = os.path.join(sync, "writes.json")
        ws = json.load(open(wp, encoding="utf-8"))
        arch = json.load(open(os.path.join(sync, "archive.json"), encoding="utf-8"))
        cf = [w for w in ws if w.get("collection") == "case_files" and w.get("op") == "set"]
        if len(cf) != len(arch):
            sys.exit(f"desk_archive rows finish: {len(cf)} case_files rows, archive.json {len(arch)} — nothing changed")
        for w, a in zip(cf, sorted(arch, key=lambda x: x["pos"])):   # by position: a renumbered id keeps its file
            w["data"].update(repo_path=a["repo_path"], repo_parts=a["repo_parts"], repo_sha256=a["repo_sha256"],
                             repo_size=int(a["repo_size"]), archived_at=now)
        json.dump(ws, open(wp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"desk_archive rows finish: archive fields on {len(cf)} row(s) -> {wp}")
        return 0
    elif mode == "processing":
        if len(argv) != 1:
            sys.exit(__doc__)
        out.append(_entry("file_requests", argv[0], {"state": "processing", "processing_at": now}, req_v))
    elif mode == "failed":
        reason = _opt(argv, "--reason") or FAIL_REASON
        if len(argv) != 1:
            sys.exit(__doc__)
        out.append(_entry("file_requests", argv[0], {"state": "failed", "done_at": now, "reason": reason}, req_v))
    else:
        sys.exit(__doc__)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def main(argv):
    repo = ROOT
    if argv[:1] == ["--repo"]:
        repo, argv = os.path.abspath(argv[1]), argv[2:]
    cmd, rest = (argv[0], list(argv[1:])) if argv else (None, [])
    if cmd == "place":
        return place(repo, rest)
    if cmd == "place-run":
        return place_run(repo, rest)
    if cmd == "verify":
        return verify(repo, rest)
    if cmd == "restore":
        return restore(repo, rest)
    if cmd == "rows":
        return rows(rest)
    sys.exit(__doc__)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main(sys.argv[1:]))
