#!/usr/bin/env python3
"""Verify DeFi Capital Flow-Price Gap data yourself – no trust in us required.

What it checks (all against FREE public files):
  day DATE          the daily fingerprint (/verify/DATE.txt): its SHA-256 equals the published one; every original file
                    of the day (/free/DATE/) has exactly the SHA-256 listed in it; the fingerprint is in a Bitcoin block
                    (OpenTimestamps proof checked against the block header's merkle root from a public block explorer).
  response FILE     a paid response you saved: its proof points to that day's fingerprint, its source files have the
                    fingerprinted SHA-256, and (once the day is free, 7 days later) every number in every row equals the
                    original CSV row given by source_file + source_row; every text field equals the translation of
                    the original given in /translations.json.
  outcomes          every live track-record observation (/performance-outcomes.csv): the relative return recomputed only
                    from the free fingerprinted files; the list is complete (no flagged token-day left out) and every
                    file used is byte-identical to its Bitcoin-timestamped fingerprint.

Requirements: Python 3.9+, standard library only (the OpenTimestamps proof is parsed here, no extra package).
Network: our site + one public block explorer.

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
import urllib.request

SITE = "https://onchainproof.dev"
EXPLORERS = ("https://mempool.space/api", "https://blockstream.info/api")
NOT_MEASURED = {"", "–", "-", "nem mért", "még nem mért"}   # empty or these = null = not measured (never zero)


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "dfpg-verify-example/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        b = r.read()
    return b if binary else b.decode("utf-8")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def today():
    """The current UTC date (the data days and the 7-day free delay are UTC)."""
    return dt.datetime.now(dt.timezone.utc).date()


def age_days(day):
    return (today() - dt.date.fromisoformat(day)).days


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
        block = None
        for ex in EXPLORERS:
            try:
                block = json.loads(get(f"{ex}/block/{get(f'{ex}/block-height/{height}').strip()}"))
                break
            except Exception:  # noqa: BLE001 – try the next explorer
                block = None
        if block is None:
            rep.missing(f"Bitcoin block {height}: no block explorer reachable – run again later")
            continue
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
            elif age_days(day) >= 8:
                rep.ok(False, f"{tag}: original files free and verifiable (7 days after the data day)",
                       (v or fday or {}).get("reason", "not listed in /free/index.json"))
            else:   # (nov. 13., R1c) a fájl-lépés nem futott -> nem teljes ellenőrzés
                rep.missing(f"{tag}: original files are not free yet (7 days after the data day) – run again then")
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
    fp_url = proof.get("fingerprint_file")
    lines = verify_day(rep, site, day, with_files=False, only_fp=fp_url) or {}
    by_name = {p.split("/")[-1]: h for p, h in lines.items()}
    for name, h in proof["source_files_sha256"].items():
        rep.ok(by_name.get(name) == h, f"{name}: the SHA-256 in the response is the fingerprinted one")
    free_from = resp["license"]["cc_by_from"]
    if today().isoformat() < free_from:   # (nov. 13., R1a) a soronkénti lépés nem futott -> nem teljes ellenőrzés
        rep.missing(f"row-by-row check possible from {free_from} (the original files become free 7 days after the data day)"
                    " – run again then")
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
        for k in text_cols & set(r) & set(orig):
            text_check(rep, tr, same_rules, k, r[k], orig[k], where)


# ---------- live track record ----------

def verify_outcomes(rep, site, tolerance_pp=0.01):
    """Every matured live observation, recomputed from the free fingerprinted files – and the list is COMPLETE: every
    flagged token-day of the free days whose horizon end is free too must be there (a bad result cannot be left out),
    and every file used is byte-identical to the Bitcoin-timestamped fingerprint (verify_day on each day used)."""
    rows = list(csv.DictReader(io.StringIO(get(f"{site}/performance-outcomes.csv"))))
    perf = json.loads(get(f"{site}/performance"))
    horizons = [int(h) for h in perf["verdict_rules"]["horizons_days"]]
    free = {x["date"]: x for x in json.loads(get(f"{site}/free/index.json"))["days"] if x.get("verifiable")}
    today_s = today().isoformat()
    cache = {}

    def free_csv(day, name):
        if (day, name) not in cache:
            url = free[day]["files"].get(name) if day in free else None
            cache[(day, name)] = list(csv.DictReader(io.StringIO(get(url)))) if url else []
        return cache[(day, name)]

    def px(day, tok):
        return next((float(x["price_usd"]) for x in free_csv(day, "relative_strength_latest.csv")
                     if x["token"] == tok and (x.get("price_usd") or "").strip() not in NOT_MEASURED), None)

    # the observations that must be there: flagged token-days of free days, horizon end free, prices + index in the files
    expected = {}
    for d in sorted(free):
        for r in free_csv(d, "flow_price_gap_latest.csv"):
            tier = (r.get("flagged") or "0").strip()
            if tier in ("", "0"):
                continue
            for h in horizons:
                e = (dt.date.fromisoformat(d) + dt.timedelta(days=h)).isoformat()
                if e not in free:
                    continue
                idx = {x["date_utc"]: x["index"] for x in free_csv(e, "altindex.csv")}
                if d in idx and e in idx and px(d, r["token"]) is not None and px(e, r["token"]) is not None:
                    expected[(h, d, r["token"])] = int(tier)
    published = {}
    for r in rows:
        if r["files_free_from"] <= today_s:
            published[(int(r["horizon_d"]), r["signal_date"], r["token"])] = r
    missing = sorted(set(expected) - set(published))
    extra = sorted(k for k in set(published) - set(expected) if k[1] in free and k[2])
    rep.ok(not missing, f"every matured observation is published ({len(expected)} expected from the free files)",
           "missing: " + ", ".join(f"{h}d {d} {t}" for h, d, t in missing[:10]))
    rep.ok(not extra, "no published observation without a flagged token in the free files",
           "extra: " + ", ".join(f"{h}d {d} {t}" for h, d, t in extra[:10]))
    bad_tier = [k for k in set(expected) & set(published) if int(published[k]["tier"]) != expected[k]]
    rep.ok(not bad_tier, "the tier of every observation equals the free signal file",
           ", ".join(f"{h}d {d} {t}" for h, d, t in sorted(bad_tier)[:10]))
    used = set()
    for k in sorted(set(expected) & set(published)):
        h, d, tok = k
        r = published[k]
        e = r["end_date"]
        idx = {x["date_utc"]: float(x["index"]) for x in free_csv(e, "altindex.csv")}
        rel = ((px(e, tok) / px(d, tok) - 1) - (idx[e] / idx[d] - 1)) * 100
        rep.ok(abs(rel - float(r["rel_return_pct"])) <= tolerance_pp,
               f"{h}d {d} {tok}: relative return {rel:+.4f}% recomputed (published {r['rel_return_pct']}%)")
        used |= {d, e}
    rep.note(f"{len(published)} / {len(rows)} observations checked (the rest are not free yet)")
    for d in sorted(used):                      # the files used are the fingerprinted, Bitcoin-timestamped ones
        verify_day(rep, site, d)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify DeFi Capital Flow-Price Gap data from free public files.")
    ap.add_argument("--site", default=SITE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("day").add_argument("date")
    sub.add_parser("response").add_argument("file")
    sub.add_parser("outcomes")
    a = ap.parse_args(argv)
    rep = Report()
    if a.cmd == "day":
        verify_day(rep, a.site, a.date)
    elif a.cmd == "response":
        verify_response(rep, a.site, a.file)
    else:
        verify_outcomes(rep, a.site)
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
