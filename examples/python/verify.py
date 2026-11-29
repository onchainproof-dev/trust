#!/usr/bin/env python3
"""Verify DeFi Capital Flow-Price Gap data yourself – no trust in us required.

What it checks (all against FREE public files):
  day DATE          the daily fingerprint (/verify/DATE.txt): its SHA-256 equals the published one; every original file
                    of the day (/free/DATE/) has exactly the SHA-256 listed in it; the fingerprint is in a Bitcoin block
                    (OpenTimestamps proof checked against the block header's merkle root from a public block explorer).
  response FILE     a paid response you saved: its proof points to that day's fingerprint, its source files have the
                    fingerprinted SHA-256, and (once the day is free, 7 days later) every number in every row equals the
                    original CSV row given by source_file + source_row; every text field equals the translation of
                    the original given in /translations.json; a row field that is not in the original row is a FAIL.
  outcomes          every live track-record observation (/performance-outcomes.csv): the relative return recomputed only
                    from the free fingerprinted files. Every file is downloaded ONCE and the very bytes that are
                    computed from are compared with the day's fingerprint, and every day read is checked against its
                    Bitcoin block – so a different file cannot be shown to the calculation and to the hash check. The
                    list is complete AND exact: every flagged token-day of a free day is either an observation (both
                    prices measured) or in /performance-dropped.csv (no measured price at the end – left out of the
                    means, never estimated), and no other row is accepted: a row that the free files do not give is a
                    FAIL. The record starts on the first live data day fixed HERE (FIRST_DAY), the horizons are fixed
                    here (7, 14, 28), and the summary in /performance (rows and mean per major methodology version,
                    tier and horizon) is recomputed from the checked rows.
                    NOT checked (printed as "NOT CHECKED", never counted as passed): the A / B / C verdict and the
                    random benchmark (they need the placebo test over the whole universe), and observations whose
                    horizon end is not free yet.

When do files become free? 7 days after the data day, WITH THAT DAY'S DAILY PUBLICATION (not at 00:00 UTC; if that
publication is late or does not pass the quality gate, with the next one). So this script asks the free /v1/status for
the newest published data day: files of days at least 7 days older than that must be free (missing = FAIL); newer ones
are "not free yet" (INCOMPLETE – run again later).

Requirements: Python 3.9+, standard library only (the OpenTimestamps proof is parsed here, no extra package).
Network: our site + one public block explorer. Every download is https and only from the service's own host (--site)
or a block explorer, at most 25 MB; any other URL the service names is refused (FAILED).

Result: "ALL CHECKS PASSED" (exit 0) only if every step ran and passed – including the Bitcoin step. If a step could not
run (the Bitcoin proof of a fresh day is still pending, or no block explorer was reachable) the result is "INCOMPLETE"
(exit 2) – run it again later. Any mismatch is "FAILED" (exit 1). A day older than 1 day without a confirmed Bitcoin
proof, or a proof in a block more than 2 days after the data day, is a FAIL: the data could have been changed later.

Examples:
  python verify.py day 2026-10-25
  python verify.py response my_paid_response.json
  python verify.py outcomes
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://onchainproof.dev"
EXPLORERS = ("https://mempool.space/api", "https://blockstream.info/api")
NOT_MEASURED = {"", "–", "-", "nem mért", "még nem mért"}   # empty or these = null = not measured (never zero)
HORIZONS = (7, 14, 28)        # the live track record's horizons in days – fixed here, not taken from the service
FIRST_DAY = "2026-10-15"      # the first live data day – fixed here, so the start of the record cannot be cut off
EXPLORER_GIVE_UP = 3          # Bitcoin blocks in a row no explorer could show: the remaining ones are not asked
FREE_DELAY_DAYS = 7           # a data day's original files are free 7 days later, with that day's daily publication
MAX_BYTES = 25_000_000        # no answer larger than this is read
ALLOWED_HOSTS = set()         # set in main(): the host of --site and the block explorers
_CACHE = {}                   # URL -> bytes: every URL is downloaded once per run
_RUN = {}                     # per-run values (the free cutoff, blocks in a row without a block explorer)
_SLOW = set()                  # block explorers that failed in this run (asked last from then on)
_sleep = time.sleep


class Refused(ValueError):
    """A URL or an answer this script does not accept (wrong scheme or host, redirect elsewhere, too large)."""


def _allowed(url):
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return u.scheme == "https" and bool(u.hostname) and u.hostname in ALLOWED_HOSTS


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "dfpg-verify-example/1"})
    # a block explorer that does not answer must not stall the run: a short limit there, and see _SLOW below
    with urllib.request.urlopen(req, timeout=10 if url.startswith(EXPLORERS) else 30) as r:
        if not _allowed(r.geturl()):
            raise Refused(f"redirected to a URL that is not allowed: {r.geturl()[:120]}")
        b = r.read(MAX_BYTES + 1)
    if len(b) > MAX_BYTES:
        raise Refused(f"answer larger than {MAX_BYTES} bytes: {url[:120]}")
    return b


def get(url, binary=False):
    """https only, only the service's own host or a block explorer; every URL is downloaded ONCE per run and the same
    bytes are used everywhere – what is hashed is exactly what is parsed and computed from."""
    if not isinstance(url, str) or not _allowed(url):
        raise Refused(f"refused URL (only https on {', '.join(sorted(ALLOWED_HOSTS))}): {str(url)[:120]}")
    if url not in _CACHE:
        _CACHE[url] = _fetch(url)
    b = _CACHE[url]
    return b if binary else b.decode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def today():
    """The current UTC date (the data days and the 7-day free delay are UTC)."""
    return dt.datetime.now(dt.timezone.utc).date()


def age_days(day):
    return (today() - dt.date.fromisoformat(day)).days


def free_cutoff(rep, site):
    """The newest data day whose original files MUST be free now: FREE_DELAY_DAYS before the newest PUBLISHED data day
    (the free /v1/status, field as_of). The free layer opens with the daily publication, not at 00:00 UTC."""
    if "cutoff" not in _RUN:
        as_of = json.loads(get(f"{site}/v1/status")).get("as_of")
        try:
            newest = dt.date.fromisoformat(as_of)
        except (TypeError, ValueError):
            raise Refused(f"/v1/status has no valid as_of: {str(as_of)[:40]}") from None
        rep.ok(newest <= today(), f"/v1/status: the newest published data day ({as_of}) is not in the future")
        if (today() - newest).days > 2:
            rep.missing(f"the service has not published a new data day since {as_of} (more than 2 days) – which newer "
                        "files must be free cannot be told; run again later")
        _RUN["cutoff"] = (newest - dt.timedelta(days=FREE_DELAY_DAYS)).isoformat()
    return _RUN["cutoff"]


class Report:
    def __init__(self):
        self.fails = 0
        self.incomplete = 0

    def missing(self, what):
        print("INCOMPLETE  " + what)
        self.incomplete += 1

    def ok(self, cond, what, info=""):
        print(("OK    " if cond else "FAIL  ") + what + (f"  [{info}]" if info and not cond else ""))
        self.fails += 0 if cond else 1
        return cond

    def note(self, what):
        print("NOTE  " + what)

    def unchecked(self, what):
        """Something this script does not verify: said out loud, so 'ALL CHECKS PASSED' is not read as more than it is."""
        print("NOT CHECKED  " + what)


def fingerprint_lines(text):
    """'sha256  path' lines of a daily fingerprint -> {path: sha256}."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and len(parts[0]) == 64 and not line.startswith("#"):
            out[parts[1]] = parts[0]
    return out


# ---------- Bitcoin (OpenTimestamps), standard library only ----------

OTS_MAGIC = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94"
OTS_BITCOIN = bytes.fromhex("0588960d73d71901")
_UNARY = {0x08: lambda m: hashlib.sha256(m).digest(), 0x02: lambda m: hashlib.sha1(m).digest(),
          0xf2: lambda m: m[::-1], 0xf3: lambda m: m.hex().encode()}
_BINARY = {0xf0: lambda m, a: m + a, 0xf1: lambda m, a: a + m}


def _varuint(s):
    value, shift = 0, 0
    while True:
        b = s.read(1)
        if not b:
            raise ValueError("unexpected end of the .ots file")
        value |= (b[0] & 0x7f) << shift
        if not b[0] & 0x80:
            return value
        shift += 7


def _varbytes(s, limit):
    n = _varuint(s)
    b = s.read(n)
    if n > limit or len(b) != n:
        raise ValueError("bad length in the .ots file")
    return b


def _walk(s, msg, out, depth):
    if depth > 256:
        raise ValueError("the .ots tree is too deep")
    while True:
        tag = s.read(1)
        if not tag:
            raise ValueError("unexpected end of the .ots file")
        more = tag[0] == 0xff
        if more:
            tag = s.read(1)
        t = tag[0]
        if t == 0x00:
            kind = s.read(8)
            out.append((kind, _varbytes(s, 8192), msg))
        elif t in _UNARY:
            _walk(s, _UNARY[t](msg), out, depth + 1)
        elif t in _BINARY:
            arg = _varbytes(s, 4096)
            _walk(s, _BINARY[t](msg, arg), out, depth + 1)
        else:
            raise ValueError(f"unsupported OpenTimestamps operation {t:#x}")
        if not more:
            return


def ots_attestations(data):
    """(file digest, [(attestation type, payload, commitment at the attestation)]) of an .ots file."""
    s = io.BytesIO(data)
    if s.read(len(OTS_MAGIC)) != OTS_MAGIC:
        raise ValueError("not an OpenTimestamps file")
    if _varuint(s) != 1:
        raise ValueError("unknown OpenTimestamps version")
    if s.read(1) != b"\x08":
        raise ValueError("only SHA-256 file digests are supported")
    digest = s.read(32)
    out = []
    _walk(s, digest, out, 0)
    if s.read(1):
        raise ValueError("trailing bytes in the .ots file")
    return digest, out


def bitcoin_check(rep, fp_bytes, ots_bytes, day, claimed=None):
    try:
        digest, atts = ots_attestations(ots_bytes)
    except ValueError as e:
        rep.ok(False, f"{day}: the .ots proof can be read", str(e))
        return
    rep.ok(digest == hashlib.sha256(fp_bytes).digest(), f"{day}: the .ots proof is for exactly this fingerprint file")
    btc = sorted({(_varuint(io.BytesIO(p)), msg[::-1].hex()) for kind, p, msg in atts if kind == OTS_BITCOIN})
    if not btc:
        if claimed == "confirmed":
            rep.ok(False, f"{day}: the index says 'confirmed', but the .ots proof has no Bitcoin attestation")
        elif age_days(day) >= 2:
            rep.ok(False, f"{day}: Bitcoin attestation present (the day is {age_days(day)} days old; confirmation takes hours)")
        else:
            rep.missing(f"{day}: the Bitcoin proof is still pending (confirmation takes hours) – run again later")
        return
    latest = dt.date.fromisoformat(day) + dt.timedelta(days=2)
    for height, root in btc:
        if _RUN.get("no_explorer", 0) >= EXPLORER_GIVE_UP:      # do not hang for minutes on every remaining day
            if not _RUN.get("gave_up"):                          # said once; every block not asked still counts
                rep.note(f"no block explorer answered for {EXPLORER_GIVE_UP} blocks in a row: from here (block {height}, "
                         f"{day}) the Bitcoin blocks of this run are not asked – each is a step that could not run")
            _RUN["gave_up"] = _RUN.get("gave_up", 0) + 1
            rep.incomplete += 1
            continue
        block = None
        for attempt in (1, 2):                 # a busy explorer: one more round after a short pause
            for ex in EXPLORERS:
                if attempt == 1 and ex in _SLOW and len(_SLOW) < len(EXPLORERS):
                    continue                   # it failed earlier in this run: ask the other one first
                try:
                    block = json.loads(get(f"{ex}/block/{get(f'{ex}/block-height/{height}').strip()}"))
                    break
                except Refused:
                    raise
                except Exception:  # noqa: BLE001 – try the next explorer
                    block = None
                    _SLOW.add(ex)
            if block is not None or attempt == 2:
                break
            _sleep(2)
        if block is None:
            _RUN["no_explorer"] = _RUN.get("no_explorer", 0) + 1
            rep.missing(f"Bitcoin block {height}: no block explorer reachable – run again later")
            continue
        _RUN["no_explorer"] = 0
        when = dt.datetime.fromtimestamp(block["timestamp"], dt.timezone.utc)
        rep.ok(block["merkle_root"] == root,
               f"Bitcoin block {height} ({when:%Y-%m-%d %H:%M} UTC) commits to this fingerprint (merkle root matches)",
               f"expected {root}, block has {block['merkle_root']}")
        rep.ok(when.date() <= latest, f"Bitcoin block {height} is at most 2 days after the data day {day}",
               f"block date {when:%Y-%m-%d}: the fingerprint was timestamped late")

# ---------- day ----------

def verify_day(rep, site, day, with_files=True, only_fp=None):
    """Every fingerprint version of the day (a same-day re-run gives version 2; the track record uses version 1).
    only_fp: check just this fingerprint (the one a saved response points to). Returns that version's lines."""
    idx = json.loads(get(f"{site}/verify/index.json"))
    entries = [p for p in idx["proofs"] if p["date"] == day and p["kind"] == "daily"]
    if only_fp:
        entries = [p for p in entries if p["file"] == only_fp]
    if not rep.ok(bool(entries), f"{day}: listed in /verify/index.json" + (f" ({only_fp})" if only_fp else "")):
        return None
    fday = None
    if with_files:
        free = json.loads(get(f"{site}/free/index.json"))
        fday = next((x for x in free["days"] if x["date"] == day), None)
    result = None
    for i, entry in enumerate(entries):
        ver = entry.get("version", i + 1)
        tag = f"{day} v{ver}" if (len(entries) > 1 or ver > 1) else day
        if len(entries) > 1 or ver > 1:
            rep.note(f"{tag}: " + ("counts in the live track record" if entry.get("counts_in_track_record", ver == 1)
                                   else "later same-day re-run, kept and free (see /corrections.json)"))
        fp = get(entry["file"], binary=True)
        rep.ok(sha(fp) == entry["fingerprint_sha256"], f"{tag}: fingerprint file SHA-256 = published value")
        text = fp.decode("utf-8")
        lines = fingerprint_lines(text)
        # (nov. 13., R1g) a lenyomat a kért napé
        head = text.splitlines()[0] if text else ""
        rep.ok(f"adatnap: {day}" in head, f"{tag}: the fingerprint is for data day {day}", head[:80])
        result = lines if result is None else result
        if with_files:
            v = None
            if fday and fday.get("verifiable"):
                v = next((x for x in fday.get("versions", []) if x.get("fingerprint") == entry["file"]), None)
                if v is None and not fday.get("versions") and ver == 1:
                    v = fday
            if v and v.get("verifiable", True) and v.get("files"):
                for path, want in lines.items():
                    name = path.split("/")[-1]
                    url = v["files"].get(name)
                    rep.ok(url is not None and sha(get(url, binary=True)) == want, f"{tag}: {name} is byte-identical",
                           "not published" if url is None else "")
            elif day <= free_cutoff(rep, site):
                rep.ok(False, f"{tag}: original files free and verifiable (7 days after the data day)",
                       (v or fday or {}).get("reason", "not listed in /free/index.json"))
            else:   # (nov. 13., R1c) a fájl-lépés nem futott -> nem teljes ellenőrzés
                rep.missing(f"{tag}: original files are not free yet (7 days after the data day, with that day's daily "
                            "publication) – run again then")
        if entry.get("ots"):
            bitcoin_check(rep, fp, get(entry["ots"], binary=True), day, entry.get("bitcoin_status"))
        elif age_days(day) >= 2:
            rep.ok(False, f"{tag}: a Bitcoin proof (.ots) is published")
        else:
            rep.missing(f"{tag}: no Bitcoin proof yet – run again later")
    return result


# ---------- a saved paid response ----------

def same(json_v, csv_v):
    """A number in the response equals the original CSV value (null = empty / not measured)."""
    s = (csv_v or "").strip()
    if json_v is None:
        return s in NOT_MEASURED
    if isinstance(json_v, (int, float)) and not isinstance(json_v, bool):
        try:
            return abs(float(s) - float(json_v)) <= 1e-9 * max(1.0, abs(float(json_v)))
        except ValueError:
            return False
    return json_v == s   # other text (token, protocol, ...) is copied as is


def text_check(rep, tr, same_rules, col, json_v, csv_v, where):
    """A text field (tier_reason, liquidity, ...) is the English translation of the Hungarian original; the exact mapping is
    /translations.json. Same translation_rules_sha256 as the response: must match. Different (the rules changed after
    the response was made): cannot be checked -> INCOMPLETE, not a pass."""
    s = (csv_v or "").strip()
    if s in NOT_MEASURED:
        return rep.ok(json_v is None, f"{where} {col}: null = not measured in the original")
    m = tr["columns"].get(col, {})
    if s in m and m[s] == json_v:
        return True
    if not same_rules:
        rep.missing(f"{where} {col}: translation rules changed since this response – text cannot be compared")
        return True
    return rep.ok(False, f"{where} {col}: the text equals the translation of the original",
                  f"original {s!r} -> {m.get(s, 'not in /translations.json')!r}, response {json_v!r}")


def verify_response(rep, site, path):
    resp = json.load(open(path, encoding="utf-8"))
    proof, day = resp["proof"], resp["as_of"]
    rep.note(f"response product={resp.get('product')} as_of={day} methodology={resp['data_basis'].get('methodology_version')}")
    if "track_record" in resp:
        rep.unchecked("the track_record block of the response: it is that day's /performance summary, not part of the "
                      "day's fingerprint – check the track record with 'outcomes'")
    fp_url = proof.get("fingerprint_file")
    lines = verify_day(rep, site, day, with_files=False, only_fp=fp_url) or {}
    by_name = {p.split("/")[-1]: h for p, h in lines.items()}
    for name, h in proof["source_files_sha256"].items():
        rep.ok(by_name.get(name) == h, f"{name}: the SHA-256 in the response is the fingerprinted one")
    free_from = resp["license"]["cc_by_from"]
    if day > free_cutoff(rep, site):      # (nov. 13., R1a) a soronkénti lépés nem futott -> nem teljes ellenőrzés
        rep.missing(f"row-by-row check possible once the original files are free: from {free_from}, with that day's "
                    "daily publication – run again then")
        return
    free = json.loads(get(f"{site}/free/index.json"))
    fday = next((x for x in free["days"] if x["date"] == day), {}) or {}
    ver = next((x for x in fday.get("versions", []) if x.get("fingerprint") == fp_url), None)
    if ver is None and not fday.get("versions"):
        ver = fday
    if not rep.ok(bool(ver and ver.get("verifiable", fday.get("verifiable")) and ver.get("files")),
                  f"{day}: the original files of this response's fingerprint version are free"):
        return
    originals = {}
    tr = json.loads(get(f"{site}/translations.json"))
    same_rules = proof.get("translation_rules_sha256") == tr.get("translation_rules_sha256")
    text_cols = set(tr.get("text_columns", []))
    # (nov. 13., R1b) minden adatsor (lista eleme, ill. a signal_token egyes sora) a forrásához kötött; a mező-leírás
    # (data.fields) nem adat. Forrás nélküli sor = FAIL (különben egy hozzáadott sor ellenőrzés nélkül átmenne).
    rows = []
    for k, v in resp["data"].items():
        if k == "fields":
            continue
        if isinstance(v, list):
            rows += [r for r in v if isinstance(r, dict)]
            rep.ok(all(isinstance(r, dict) for r in v), f"data.{k}: every element is a row")
        elif isinstance(v, dict):
            rows.append(v)
    for r in rows:
        name = r.get("source_file")
        if not rep.ok(bool(name) and isinstance(r.get("source_row"), int) and r["source_row"] >= 1,
                      "every data row names its source_file and source_row", str({k: r[k] for k in list(r)[:3]})):
            continue
        if name not in originals:
            url = ver["files"].get(name)
            if not rep.ok(url is not None, f"{name}: the original file is published"):
                continue
            raw = get(url, binary=True)
            rep.ok(sha(raw) == by_name.get(name), f"{name}: downloaded original matches the fingerprint")
            originals[name] = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
        orig = originals[name][r["source_row"] - 1]
        where = f"{name} row {r['source_row']}"
        bad = [k for k, v in r.items() if k in orig and k not in text_cols and not same(v, orig[k])]
        rep.ok(not bad, f"{where}: every number and code equals the original", ", ".join(bad))
        extra = sorted(set(r) - set(orig) - {"source_file", "source_row"})   # a field with no original cannot be checked
        rep.ok(not extra, f"{where}: no field outside the original row", ", ".join(extra)[:120])
        for k in text_cols & set(r) & set(orig):
            text_check(rep, tr, same_rules, k, r[k], orig[k], where)


# ---------- live track record ----------

def _major(version):
    """'2.4.2' -> '2'; a day whose status file names no version -> 'not recorded' (the keys of the published summary)."""
    p = str(version or "").split(".")
    return p[0] if len(p) == 3 and all(x.isdigit() for x in p) else "not recorded"


def verify_outcomes(rep, site, tolerance_pp=0.01, first_day=None):
    """Every matured live observation, recomputed from the free fingerprinted files – and the list is COMPLETE and EXACT:
    every flagged token-day of the free days whose horizon end is free too must be there (a bad result cannot be left
    out), an observation without a measured end price must be in the dropped list, and a row the free files do not give
    is a FAIL (a good result cannot be added). The record starts on FIRST_DAY, fixed in this script.
    Every file is downloaded once; the bytes computed from are the bytes compared with the day's fingerprint, and the
    fingerprint of every day read is checked against its Bitcoin block."""
    first_day = first_day or FIRST_DAY
    rows = list(csv.DictReader(io.StringIO(get(f"{site}/performance-outcomes.csv"))))
    dropped = list(csv.DictReader(io.StringIO(get(f"{site}/performance-dropped.csv"))))
    perf = json.loads(get(f"{site}/performance"))
    theirs = [int(h) for h in perf["verdict_rules"]["horizons_days"]]
    rep.ok(theirs == list(HORIZONS), f"the track record's horizons are the fixed {list(HORIZONS)} days", str(theirs))
    cutoff = free_cutoff(rep, site)
    newest_published = (dt.date.fromisoformat(cutoff) + dt.timedelta(days=FREE_DELAY_DAYS)).isoformat()
    index = {x["date"]: x for x in json.loads(get(f"{site}/free/index.json"))["days"]}
    proofs = [p for p in json.loads(get(f"{site}/verify/index.json"))["proofs"] if p.get("kind") == "daily"]
    unverifiable = sorted(d for d, x in index.items() if not x.get("verifiable"))
    rep.ok(not unverifiable, "every day listed in /free/index.json is verifiable",
           ", ".join(f"{d} ({index[d].get('reason', 'no reason given')})" for d in unverifiable[:10]))
    free_days = sorted(d for d, x in index.items() if x.get("verifiable") and d >= first_day)
    files_of, fp_names, cache, failed = {}, {}, {}, set()

    def day_files(day):
        """file name -> (URL, fingerprinted SHA-256) of the fingerprint version that counts in the track record; the
        fingerprint itself is checked here (published SHA-256, data day, Bitcoin block) – once per day."""
        if day not in files_of:
            files_of[day] = None
            fday = index.get(day)
            ents = [p for p in proofs if p["date"] == day]
            ent = next((p for i, p in enumerate(ents) if p.get("counts_in_track_record", p.get("version", i + 1) == 1)), None)
            if fday and fday.get("verifiable"):
                ver = None
                if ent:
                    ver = next((x for x in fday.get("versions", []) if x.get("fingerprint") == ent["file"]), None)
                    if ver is None and not fday.get("versions"):
                        ver = fday
                if rep.ok(bool(ver and ver.get("verifiable", True) and ver.get("files")),
                          f"{day}: its track-record fingerprint version is in /verify/index.json and /free/index.json"):
                    lines = verify_day(rep, site, day, with_files=False, only_fp=ent["file"]) or {}
                    fp_names[day] = {p.split("/")[-1]: h for p, h in lines.items()}
                    files_of[day] = {n: (u, fp_names[day].get(n)) for n, u in ver["files"].items()}
        return files_of[day]

    def free_bytes(day, name):
        """A free file – only if exactly these bytes have the SHA-256 in the day's fingerprint (else None)."""
        if (day, name) not in cache:
            fs, got = day_files(day), None
            if fs and name in fs:
                url, want = fs[name]
                raw = get(url, binary=True)
                if rep.ok(want is not None and sha(raw) == want, f"{day}: {name} is byte-identical to the fingerprint"):
                    got = raw
            elif name in fp_names.get(day, {}) and (day, name) not in failed:
                # the day's Bitcoin-timestamped fingerprint names this file, so it exists: it must be free too
                failed.add((day, name))
                rep.ok(False, f"{day}: {name} is in the day's fingerprint, so it must be free and listed")
            cache[(day, name)] = got
        return cache[(day, name)]

    def free_csv(day, name):
        if (day, name, "rows") not in cache:
            raw = free_bytes(day, name)
            cache[(day, name, "rows")] = list(csv.DictReader(io.StringIO(raw.decode("utf-8")))) if raw is not None else []
        return cache[(day, name, "rows")]

    def px(day, tok):
        return next((float(x["price_usd"]) for x in free_csv(day, "relative_strength_latest.csv")
                     if x["token"] == tok and (x.get("price_usd") or "").strip() not in NOT_MEASURED), None)

    def version_of(day):
        """The methodology version in the day's fingerprinted status.json ('not recorded' if it names none)."""
        raw = free_bytes(day, "status.json")
        v = json.loads(raw.decode("utf-8")).get("methodology_version") if raw is not None else None
        return v if isinstance(v, str) and v else "not recorded"

    def plus(day, n):
        return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()

    # no day left out, and the start is not cut off: the record begins on first_day (fixed in this script); EVERY free
    # day's fingerprinted altindex.csv names the data days up to it (a day once timestamped there cannot be dropped
    # later), and a fingerprinted daily proof is a data day too. Each of them from first_day up to the cutoff must be
    # in /free/index.json (verifiable – checked above).
    if rep.ok(bool(free_days), "/free/index.json lists free days"):
        newest = free_days[-1]
        if first_day <= cutoff:
            rep.ok(first_day in index, f"the first live data day ({first_day}) is in /free/index.json (the start of the "
                                       "record is not cut off)", f"the list starts on {min(index)}")
        named = {x["date_utc"] for d in free_days for x in free_csv(d, "altindex.csv")} | {p["date"] for p in proofs}
        left_out = sorted(d for d in named if first_day <= d <= cutoff and d not in index)
        rep.ok(not left_out, "every data day up to the free cutoff is in /free/index.json (no day left out)",
               "missing: " + ", ".join(left_out[:10]))
        behind = (dt.date.fromisoformat(cutoff) - dt.date.fromisoformat(newest)).days
        rep.ok(behind <= 2, f"the newest free day ({newest}) is at most 2 days behind the free cutoff ({cutoff})",
               f"{behind} days behind")
        gaps = [d for d in (plus(first_day, i) for i in range((dt.date.fromisoformat(newest)
                                                                 - dt.date.fromisoformat(first_day)).days + 1))
                if d not in index]
        if gaps:
            rep.note(f"{len(gaps)} calendar day(s) without a data day (a day that failed the quality gate is not "
                     f"published): {', '.join(gaps[:10])}")

    # what the free files give: every flagged token-day of a free day whose horizon end is a free day is EITHER an
    # observation (index on both days, price on both days) OR dropped (price at the start, none at the end)
    expected, expected_drop, no_end_day, no_start = {}, {}, 0, 0
    for d in free_days:
        for r in free_csv(d, "flow_price_gap_latest.csv"):
            tier = (r.get("flagged") or "0").strip()
            if tier in ("", "0"):
                continue
            for h in HORIZONS:
                e = plus(d, h)
                if e not in free_days:
                    no_end_day += 1 if e <= cutoff else 0      # the horizon ends on a day without published data
                    continue
                idx = {x["date_utc"]: x["index"] for x in free_csv(e, "altindex.csv")}
                if d not in idx or e not in idx:
                    no_end_day += 1
                elif px(d, r["token"]) is None:
                    no_start += 1
                elif px(e, r["token"]) is None:
                    expected_drop[(h, d, r["token"])] = int(tier)
                else:
                    expected[(h, d, r["token"])] = int(tier)

    def key(r):
        return (int(r["horizon_d"]), r["signal_date"], r["token"])

    def label(keys):
        return ", ".join(f"{h}d {d} {t}" for h, d, t in sorted(keys)[:10])

    # every published row is looked at: none may be listed twice, lie outside the record, or stay unchecked silently
    published, pub_drop, later = {}, {}, []
    for name, lst, into in (("outcomes", rows, published), ("dropped", dropped, pub_drop)):
        keys = [key(r) for r in lst]
        seen = set()
        twice = {k for k in keys if k in seen or seen.add(k)}
        rep.ok(not twice, f"/performance-{name}.csv: no observation is listed twice", label(twice))
        outside = [k for k, r in zip(keys, lst)
                   if k[0] not in HORIZONS or r["end_date"] != plus(k[1], k[0]) or k[1] < first_day
                   or r["end_date"] > newest_published]
        rep.ok(not outside, f"/performance-{name}.csv: every row has a fixed horizon, starts on or after {first_day} and "
                            f"ends {list(HORIZONS)} days later, not after the newest published day", label(outside))
        for k, r in zip(keys, lst):
            if k in outside:
                continue
            if r["end_date"] <= cutoff or r["end_date"] in free_days:
                into[k] = r
            else:
                later.append(k)
    if later:
        rep.missing(f"{len(later)} published row(s) end after the free cutoff ({cutoff}) – they cannot be checked yet; "
                    f"run again later: {label(later)}")
    missing, extra = set(expected) - set(published), set(published) - set(expected)
    rep.ok(not missing, f"every matured observation is published ({len(expected)} expected from the free files)",
           "missing: " + label(missing))
    rep.ok(not extra, "every published observation is a flagged token-day of a free day with both prices in the free files "
                      "(no row can be added)", "extra: " + label(extra))
    missing_d, extra_d = set(expected_drop) - set(pub_drop), set(pub_drop) - set(expected_drop)
    rep.ok(not missing_d, f"every observation without a measured end price is in /performance-dropped.csv "
                          f"({len(expected_drop)} expected from the free files)", "missing: " + label(missing_d))
    rep.ok(not extra_d, "every dropped row is a flagged token-day with a start price and no end price in the free files",
           "extra: " + label(extra_d))
    both = {**{k: (published[k], expected[k]) for k in set(expected) & set(published)},
            **{k: (pub_drop[k], expected_drop[k]) for k in set(expected_drop) & set(pub_drop)}}
    bad_tier = [k for k, (r, t) in both.items() if (r.get("tier") or "").strip() != str(t)]
    rep.ok(not bad_tier, "the tier of every row equals the free signal file", label(bad_tier))
    bad_ver = [k for k, (r, _t) in both.items() if (r.get("methodology_version") or "") != version_of(k[1])]
    rep.ok(not bad_ver, "the methodology version of every row is the one in the signal day's fingerprinted status.json",
           label(bad_ver))
    for k in sorted(set(expected) & set(published)):
        h, d, tok = k
        r = published[k]
        e = r["end_date"]
        idx = {x["date_utc"]: float(x["index"]) for x in free_csv(e, "altindex.csv")}
        ret = (px(e, tok) / px(d, tok) - 1) * 100
        rel = ret - (idx[e] / idx[d] - 1) * 100
        rep.ok(abs(rel - float(r["rel_return_pct"])) <= tolerance_pp,
               f"{h}d {d} {tok}: relative return {rel:+.4f}% recomputed (published {r['rel_return_pct']}%)")
        if (r.get("abs_return_pct") or "") != "":
            rep.ok(abs(ret - float(r["abs_return_pct"])) <= tolerance_pp,
                   f"{h}d {d} {tok}: absolute return {ret:+.4f}% recomputed (published {r['abs_return_pct']}%)")

    # the summary in /performance: recomputed from the rows of the file (each row was tied to the free files above)
    out = perf.get("live", {}).get("outcomes", {})
    rep.ok(out.get("rows") == len(rows) and out.get("dropped_rows") == len(dropped),
           "/performance names the number of rows of both files", f"{out.get('rows')} / {len(rows)}, "
           f"{out.get('dropped_rows')} / {len(dropped)}")
    acc = {}
    for r in rows:
        for t in ((r.get("tier") or "").strip(), "any"):
            acc.setdefault(_major(r.get("methodology_version")), {}).setdefault(t, {}) \
               .setdefault(f"{int(r['horizon_d'])}d", []).append(float(r["rel_return_pct"]))
    mine = {m: {t: {h: (len(v), sum(v) / len(v)) for h, v in hz.items()} for t, hz in ts.items()} for m, ts in acc.items()}
    summary = out.get("summary")
    flat_mine = {(m, t, h): v for m, ts in mine.items() for t, hz in ts.items() for h, v in hz.items()}
    flat_theirs = {(m, t, h): v for m, ts in (summary or {}).items() for t, hz in ts.items() for h, v in hz.items()}
    wrong = sorted(k for k in set(flat_mine) | set(flat_theirs)
                   if k not in flat_mine or k not in flat_theirs or flat_theirs[k].get("rows") != flat_mine[k][0]
                   or not isinstance(flat_theirs[k].get("mean_rel_return_pct"), (int, float))
                   or abs(flat_theirs[k]["mean_rel_return_pct"] - flat_mine[k][1]) > 0.0002)
    rep.ok(isinstance(summary, dict) and not wrong,
           f"the summary in /performance (rows and mean relative return per major version, tier and horizon: "
           f"{len(flat_mine)} cells) equals the rows of the outcomes file",
           "; ".join(f"version {m} tier {t} {h}" for m, t, h in wrong[:6]) if isinstance(summary, dict) else "no summary")
    # the per-tier live numbers also count observations that are not free yet: they can only be MORE than the file has
    cur, n_later, less = _major(perf.get("current_methodology_version")), 0, []
    drop_n = {}
    for r in dropped:
        for t in ((r.get("tier") or "").strip(), "any"):
            kk = (_major(r.get("methodology_version")), t, f"{int(r['horizon_d'])}d")
            drop_n[kk] = drop_n.get(kk, 0) + 1
    for t, tv in perf.get("live", {}).get("tiers", {}).items():
        for h, hv in tv.get("horizons", {}).items():
            n_file = flat_mine.get((cur, t, h), (0, 0))[0]
            n_live = hv.get("observations") or 0
            x = str(hv.get("dropped_signals") or "0 / 0").split("/")[0].strip()
            if n_live < n_file or not x.isdigit() or int(x) < drop_n.get((cur, t, h), 0):
                less.append(f"tier {t} {h}")
            n_later += (n_live - n_file) if t == "any" else 0
    rep.ok(not less, f"the live numbers in /performance (version {cur}.x) count at least the rows of the two files",
           ", ".join(less[:8]))
    if no_start:
        rep.note(f"{no_start} flagged token-day horizon(s) without a measured start price in the free files (no observation)")
    if no_end_day:
        rep.note(f"{no_end_day} flagged token-day horizon(s) end on a day without published data (no observation)")
    if n_later > 0:
        rep.unchecked(f"{n_later} observation(s) counted in /performance whose horizon end is not free yet (they are not "
                      "in the outcomes file) – run again later")
    rep.unchecked("the A / B / C verdict and the random benchmark in /performance: they need the placebo test over the "
                  "whole universe (the rules: /performance, verdict_rules)")
    rep.note(f"{len(set(expected) & set(published))} observation(s) recomputed, {len(set(expected_drop) & set(pub_drop))} "
             f"dropped one(s) confirmed; {len([d for d in files_of if files_of[d]])} days read, each against its "
             "Bitcoin-timestamped fingerprint")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify DeFi Capital Flow-Price Gap data from free public files.")
    ap.add_argument("--site", default=SITE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("day").add_argument("date")
    sub.add_parser("response").add_argument("file")
    sub.add_parser("outcomes").add_argument("--first-day", default=FIRST_DAY,
                                            type=lambda v: dt.date.fromisoformat(v).isoformat(),
                                            help="first live data day of the service (only for another deployment)")
    a = ap.parse_args(argv)
    rep = Report()
    _CACHE.clear()
    _RUN.clear()
    _SLOW.clear()
    ALLOWED_HOSTS.clear()
    ALLOWED_HOSTS.update(h for h in (urllib.parse.urlsplit(u).hostname for u in (a.site,) + EXPLORERS) if h)
    try:
        if not _allowed(a.site):
            raise Refused(f"--site must be an https URL: {a.site[:120]}")
        if a.cmd == "day":
            verify_day(rep, a.site, a.date)
        elif a.cmd == "response":
            verify_response(rep, a.site, a.file)
        else:
            verify_outcomes(rep, a.site, first_day=a.first_day)
    except Refused as e:      # a URL / answer we do not accept: nothing after it can be trusted
        rep.ok(False, "every download is https, from the service's own host or a block explorer, and not oversized", str(e))
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):      # a file the service itself names (or must have) is not there
            rep.ok(False, "every file the service names can be downloaded", f"HTTP {e.code}: {str(e.url)[:120]}")
        else:
            rep.missing(f"the service answered HTTP {e.code} ({str(e.url)[:120]}) – nothing can be concluded; run again later")
    except OSError as e:          # no connection / timeout: the run stopped here
        rep.missing(f"a download did not complete ({type(e).__name__}: {str(e)[:120]}) – run again later")
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:      # not the documented shape
        rep.ok(False, "every answer of the service has the documented shape (the run stopped at the first one that does not)",
               f"{type(e).__name__}: {str(e)[:160]}")
    if _RUN.get("gave_up"):
        print(f"INCOMPLETE  {_RUN['gave_up']} Bitcoin block(s) not asked (no block explorer reachable) – run again later")
    if rep.fails:
        print(f"\n{rep.fails} CHECK(S) FAILED")
        return 1
    if rep.incomplete:
        print(f"\nINCOMPLETE: {rep.incomplete} step(s) could not run – nothing failed, but this is not a full verification")
        return 2
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
