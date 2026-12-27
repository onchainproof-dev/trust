#!/usr/bin/env python3
"""Sync this public repository from the PUBLIC website https://onchainproof.dev – nothing else.

Why this design: everything that lands here is, byte for byte, already public on the live site. The private
development repository never pushes anything here; there is no cross-repository token.

Guards (all must pass, otherwise nothing is written – all or nothing):
  * allow-list of repository files; nothing else may exist here (hidden files and symlinks included);
  * fetch: exactly the requested URL (redirects refused), bounded size, expected shape per file;
  * examples: their SHA-256 must equal the values PINNED in this file (changed only by a reviewed commit) –
    a compromised website cannot ship new code here;
  * links: every URL must point to an allowed host; every e-mail address must be the published contact address;
  * secrets: key / token / private-key shapes, key-carrying URL parameters, internal endpoints; JSON is also scanned
    after decoding.
Run:  python tools/sync.py --check   (fetch + guards, writes nothing)
      python tools/sync.py --write   (fetch + guards + write; the workflow then stages only --list paths)
      python tools/sync.py --list    (the paths the workflow may stage)
Standard library only.
"""
import argparse
import csv
import hashlib
import io
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://onchainproof.dev"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_BYTES = 2_000_000
HEADLINE = "We are building trust!"
ALLOWED_HOSTS = {"onchainproof.dev", "mempool.space", "blockstream.info", "creativecommons.org"}
ALLOWED_EMAILS = {"contact@onchainproof.dev"}
# Exact third-party links that may appear (only these whole URLs, never the host in general): the PayAPI Market listing
# badge in the README, shown only while the site's daily directory check says the listing is live (TRUST.md line).
PAYAPI_LISTING = "https://payapi.market/api/defi-capital-flow-price-gap"
PAYAPI_BADGE = "https://payapi.market/badge/defi-capital-flow-price-gap.svg"
ALLOWED_URLS = (PAYAPI_LISTING, PAYAPI_BADGE)
_EXACT_URL = re.compile("(?:" + "|".join(re.escape(u) for u in ALLOWED_URLS) + r")(?=[)\s\"'>]|$)")
PAYAPI_LIVE = re.compile(r"PayAPI Market listing \(checked \d{4}-\d{2}-\d{2}, daily\): live\.")

# repository path -> (path on the public site, expected shape)
ALLOW = {
    "TRUST.md": ("/trust.md", "md"),
    "methodology/METHODOLOGY.en.md": ("/methodology.en", "md"),
    "methodology/METHODOLOGY.hu.md": ("/methodology", "md"),
    "terms.md": ("/terms", "md"),
    "privacy.md": ("/privacy", "md"),
    "records/corrections.json": ("/corrections.json", "json"),
    "records/corrections.csv": ("/corrections.csv", "csv"),
    "records/coverage.json": ("/coverage.json", "json"),
    "records/performance.json": ("/performance", "json"),
    "records/performance-outcomes.csv": ("/performance-outcomes.csv", "csv"),
    "records/performance-dropped.csv": ("/performance-dropped.csv", "csv"),
    "records/verify-index.json": ("/verify/index.json", "json"),
    "examples/README.md": ("/examples/README.md", "md"),
    "examples/python/verify.py": ("/examples/python/verify.py", "code"),
    "examples/python/pay.py": ("/examples/python/pay.py", "code"),
    "examples/node/verify.mjs": ("/examples/node/verify.mjs", "code"),
    "examples/node/pay.mjs": ("/examples/node/pay.mjs", "code"),
    "mcp/tools.json": ("/mcp-tools.json", "json"),
    "SKILL.md": ("/SKILL.md", "skill"),
}
# PINNED: changed only by a reviewed human commit (a mismatch stops the sync; nothing is written)
EXAMPLE_SHA256 = {
    "examples/README.md": "1d99e157eeee635edf33712185a46eb9f6c53f7cdd5ce7584e6f45c05a2a0287",
    "examples/node/pay.mjs": "3078c9cbd31ef43d0c9bc9ce7761fe5f904aaac0d15f427af479e883b049b254",
    "examples/node/verify.mjs": "da1d86fca35292a5fb6961fe122262be7d7343d5fcdf0706e5f6725cbcfa8a42",
    "examples/python/pay.py": "ea62466863a9031c34f562de3b9421c75afade1210dbbd3386bf961e1ca6503c",
    "examples/python/verify.py": "2e9973e45bc0b6e15e920b4dcab660a2c641ef0adb5e4b2650e646546b7ddad0",
}
# TRANSITION: the hash of the version that is still live until the site's next daily publication. Accepted next to the
# pinned one so that the sync keeps working across a change of an example; removed by the next reviewed commit.
# Empty when no change of an example is in progress.
EXAMPLE_SHA256_PREVIOUS = {}
# A record the site starts to publish with its next daily publication. Until it is there it is skipped – but only as
# long as this repository has never had it: once synced, a missing file stops the sync like any other.
# Empty when every listed record is already published.
NOT_YET_LIVE = set()
GENERATED = {"README.md"}
STATIC = {"LICENSE", "DATA-LICENSE", ".gitignore", "tools/sync.py", "tools/test_sync.py",
          "mcp/bridge.mjs", "mcp/package.json", "mcp/test.mjs", "mcp/README.md",
          ".github/workflows/sync.yml", ".github/workflows/verify.yml"}

# Generic secret shapes (case-insensitive). Nothing here names an internal system.
FORBIDDEN = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "PEM private key"),
    (r"(?:private[ _-]?key|privkey|secret|seed|mnemonic|\bpk)\W{0,6}(?:0x)?[0-9a-f]{64}\b", "private key next to its name"),
    (r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}", "GitHub token"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "Slack token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS key"),
    (r"\bsk[-_](?:ant-|live_|test_)?[A-Za-z0-9_-]{20,}", "API secret key"),
    (r"organizations/[0-9a-f-]{36}/apiKeys", "cloud API key id"),
    (r"[?&](?:api[_-]?key|apikey|key|dkey|token|access_token|auth|secret)=[A-Za-z0-9_-]{8,}", "key in a URL"),
    ("/inter" "nal/", "internal endpoint"),   # split so that this file does not match itself
    (r"^\s*(?:from|import)\s+(?:backtest|track_record|collector)\b", "closed source import"),
]
_FORBIDDEN = [(re.compile(p, re.I | re.M), why) for p, why in FORBIDDEN]
# case-sensitive: an UPPER_CASE name ending in KEY/TOKEN/SECRET/PASSWORD with a value assigned
_ENV_SECRET = re.compile(r"\b[A-Z][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_+/=-]{8,}")
# Links: the host is taken from a real URL parse, not from a loose pattern. Anything that a browser or GitHub could turn
# into a link to another host is a problem: other schemes, user-info, escapes, non-ASCII hosts, "//host", bare "www.".
_SCHEME = re.compile(r"(?<![A-Za-z0-9+.-])([A-Za-z][A-Za-z0-9+.-]{1,15}):([/\\]{1,3})([^\s<>\"'`)\]]*)")
_PROTO_REL = re.compile(r"(?:\(|=\s*[\"']?|\]:)\s*<?\s*//([^\s/)\"'<>]+)")
_WWW = re.compile(r"(?<![A-Za-z0-9/@._-])www\.[A-Za-z0-9.-]+", re.I)
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def link_problems(text):
    """Hosts / link forms in the text that are not plainly one of ALLOWED_HOSTS."""
    bad = set()
    text = _EXACT_URL.sub("", text)            # only the whole allowed URL, followed by a delimiter, is exempt
    for m in _SCHEME.finditer(text):
        scheme, slashes, rest = m.group(1).lower(), m.group(2), m.group(3)
        if scheme not in ("http", "https"):
            if slashes.startswith("//") or "\\" in slashes:
                bad.add(f"scheme {scheme}")
            continue
        if slashes != "//":
            bad.add("malformed link")
            continue
        netloc = re.split(r"[/?#]", rest, maxsplit=1)[0].rstrip(".,;:!?*")
        if not netloc:
            continue                           # a bare "https://" in prose or code is not a link
        if any(c in netloc for c in "@%_\\") or not netloc.isascii():
            bad.add(f"host form {netloc[:40]!r}")
            continue
        try:
            host = (urllib.parse.urlsplit("https://" + netloc).hostname or "").lower().rstrip(".")
        except ValueError:
            host = ""
        if host not in ALLOWED_HOSTS:
            bad.add(host or f"host form {netloc[:40]!r}")
    for rx in (_PROTO_REL, _WWW):
        for m in rx.finditer(text):
            host = (m.group(1) if rx is _PROTO_REL else m.group(0)).lower().rstrip(".").split(":")[0]
            if host not in ALLOWED_HOSTS:
                bad.add(host)
    return sorted(bad)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"redirect refused -> {newurl}", headers, fp)


_OPENER = urllib.request.build_opener(_NoRedirect)


def fetch(path, tries=3):
    last = None
    url = SITE + path
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"user-agent": "onchainproof-public-repo-sync/1.0", "accept": "*/*"})
            with _OPENER.open(req, timeout=30) as r:
                if r.status != 200 or r.geturl() != url:
                    raise RuntimeError(f"HTTP {r.status} at {r.geturl()}")
                data = r.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise RuntimeError(f"larger than {MAX_BYTES} bytes")
                return data
        except Exception as e:   # noqa: BLE001
            last = e
    raise RuntimeError(f"{path}: {last}")


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def scan(name, data):
    """List of problems in one file (empty = clean)."""
    out = []
    if len(data) > MAX_BYTES:
        return [f"{name}: too large ({len(data)} bytes)"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return [f"{name}: not UTF-8 text"]
    texts = [text]
    if name.endswith(".json"):
        try:
            texts.append("\n".join(_strings(json.loads(text))))
        except ValueError:
            out.append(f"{name}: not valid JSON")
    for t in list(texts):                      # also what the text becomes after HTML-entity decoding
        u = html.unescape(t)
        if u != t:
            texts.append(u)
    for t in texts:
        for rx, why in _FORBIDDEN:
            m = rx.search(t)
            if m:
                out.append(f"{name}: {why} ({m.group(0)[:10]}…)")
        m = _ENV_SECRET.search(t)
        if m:
            out.append(f"{name}: secret value ({m.group(0)[:10]}…)")
        hosts = link_problems(t)
        if hosts:
            out.append(f"{name}: link to a host not on the allow-list: {hosts[:3]}")
        mails = {e.lower() for e in _EMAIL.findall(t)} - ALLOWED_EMAILS
        if mails:
            out.append(f"{name}: e-mail address other than the published contact ({len(mails)})")
    return sorted(set(out))


def shape_ok(kind, data):
    t = data.decode("utf-8", "replace")
    if kind == "md":
        return t.startswith("# ")
    if kind == "skill":   # an Agent Skill: YAML front matter (name first), then a markdown heading
        head, sep, rest = t.partition("\n---\n\n")
        return bool(sep) and head.startswith("---\nname: ") and rest.startswith("# ")
    if kind == "json":
        try:
            return isinstance(json.loads(t), (dict, list))
        except ValueError:
            return False
    if kind == "csv":
        first = t.split("\n", 1)[0]
        return "," in first and not first.lstrip().startswith(("{", "<", "#"))
    return not t.lstrip().startswith(("<", "{"))   # code: never an HTML page or a JSON error body


_TOOL_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_PRICE = re.compile(r"(0|0\.\d{1,6}|[1-9]\d{0,2}(\.\d{1,6})?)")


def mcp_section(card):
    """(Dec 18) 'Use it from an MCP client': the server address and the tool list come ONLY from the site's own server
    card (names, summaries, prices) – no hand-written tool or price. A card without tools, or with an unexpected value,
    stops the sync (RuntimeError)."""
    url = f"{SITE}/mcp"
    remotes = [r.get("url") for r in card.get("remotes") or [] if isinstance(r, dict)]
    if url not in remotes:
        raise RuntimeError(f"the server card does not name {url} as its remote")
    tools = card.get("tools")
    if not isinstance(tools, list) or not tools:
        raise RuntimeError("the server card has no tools")
    rows, seen = [], set()
    for t in tools:
        name, summ, price = (t or {}).get("name"), (t or {}).get("summary"), str((t or {}).get("price_usdc", ""))
        if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name) or name in seen:
            raise RuntimeError(f"unexpected tool name in the server card: {name!r}")
        if not isinstance(summ, str) or not summ.strip() or any(c in summ for c in "|`\n\r<>[]"):
            raise RuntimeError(f"unexpected tool summary in the server card: {name}")
        if not _PRICE.fullmatch(price):
            raise RuntimeError(f"unexpected tool price in the server card: {name} {price!r}")
        seen.add(name)
        rows.append(f"| `{name}` | {summ.strip()} | {'free' if float(price) == 0 else price} |")
    return ["## Use it from an MCP client", "",
            f"Remote MCP server (streamable HTTP): `{url}` – no account, no API key.", "",
            "Claude Code:", "", "```", f"claude mcp add --transport http onchainproof {url}", "```", "",
            "Clients with an `mcpServers` JSON config (the exact field names differ by client):", "",
            "```json", '{ "mcpServers": { "onchainproof": { "url": "' + url + '" } } }', "```", "",
            "| Tool | What it returns | Price (USDC) |", "|---|---|---|", *rows, "",
            "Paid tools first answer with an x402 payment offer; nothing is charged until a signed payment is sent. "
            "This list is generated from the site's server card (/.well-known/mcp.json) at every sync.", ""]


def build_readme(trust, card, has_skill=False):
    """README = the headline + the canonical description (the same text as on every directory) + where to check."""
    about = (card.get("about") or "").strip()
    if not about:
        raise RuntimeError("the server card has no 'about' text")
    m = re.search(r"Latest data day confirmed in a Bitcoin block: \*\*(\d{4}-\d{2}-\d{2})\*\*", trust)
    day = m.group(1) if m else None
    mcp_lines = mcp_section(card)
    badges = "[![Independent verification](../../actions/workflows/verify.yml/badge.svg)](../../actions/workflows/verify.yml)"
    if PAYAPI_LIVE.search(trust):              # the listing badge only while the daily directory check says it is live
        badges += f" [![Settlement-verified on PayAPI Market]({PAYAPI_BADGE})]({PAYAPI_LISTING})"
    lines = [f"# {HEADLINE}", "", about, "",
             badges,
             "",
             "Every day a public workflow in this repository re-checks a Bitcoin-confirmed data day with the same open "
             "script anyone can run (`examples/python/verify.py`): every original file of the day, the daily SHA-256 "
             "fingerprint and its OpenTimestamps proof against a public block explorer, plus the live track record "
             "recomputed from those files. It also fails if the newest Bitcoin confirmation gets old. Its log is public; "
             "a red badge stays visible.", "",
             "## Check it yourself", "",
             "- [TRUST.md](TRUST.md) – the latest confirmed day, the verification steps, prices and buyer rules"
             + (f" (as of data day {day})" if day else ""),
             *(["- [SKILL.md](SKILL.md) – how an agent uses the service step by step (Agent Skill format)"] if has_skill else []),
             "- [examples/](examples/) – verify and pay scripts (MIT)",
             "- [methodology/](methodology/) – the rules, versioned and Bitcoin-timestamped (English translation; "
             "the Hungarian file is the authoritative original)",
             "- [records/](records/) – corrections, coverage changes, the live track record and every day's fingerprint",
             "- [terms.md](terms.md), [privacy.md](privacy.md)",
             "- [mcp/](mcp/) – a thin stdio bridge to the live MCP server (MIT, no dependencies)", "",
             *mcp_lines,
             f"Live service: {SITE} · MCP: {SITE}/mcp (listed in the official MCP Registry, which names this repository) · "
             "This repository is synced daily from the public site, plus the bridge in mcp/; the code of the server itself "
             "and the data collection and evaluation code are not published here.", "",
             "Code: MIT ([LICENSE](LICENSE)). Data: as in the terms ([DATA-LICENSE](DATA-LICENSE)). Not investment advice.", ""]
    return "\n".join(lines).encode("utf-8")


def collect(fetcher=fetch, root=ROOT):
    """Fetch everything, run every guard. Returns (files, problems). Nothing is written here."""
    files, problems = {}, []
    unpinned = sorted(p for p in ALLOW if p.startswith("examples/") and p not in EXAMPLE_SHA256)
    if unpinned:
        return {}, [f"example without a pinned hash: {unpinned}"]
    try:
        for repo_path, (site_path, _kind) in ALLOW.items():
            try:
                files[repo_path] = fetcher(site_path)
            except Exception:   # noqa: BLE001
                if repo_path not in NOT_YET_LIVE or os.path.exists(os.path.join(root, repo_path)):
                    raise
        card = json.loads(fetcher("/.well-known/mcp.json"))
        files["README.md"] = build_readme(files["TRUST.md"].decode("utf-8"), card, has_skill="SKILL.md" in files)
    except Exception as e:   # noqa: BLE001
        return {}, [f"fetch failed: {e}"]
    for repo_path, data in files.items():
        problems += scan(repo_path, data)
        kind = ALLOW.get(repo_path, (None, "md"))[1]
        if not shape_ok(kind, data):
            problems.append(f"{repo_path}: unexpected content (expected {kind})")
        if repo_path in EXAMPLE_SHA256:
            got = hashlib.sha256(data).hexdigest()
            if got not in (EXAMPLE_SHA256[repo_path], EXAMPLE_SHA256_PREVIOUS.get(repo_path)):
                problems.append(f"{repo_path}: differs from the PINNED SHA-256 ({got[:12]}) – review and update the pin by hand")
    return files, problems


def _old(root, repo_path):
    try:
        with open(os.path.join(root, repo_path), "rb") as f:
            return f.read()
    except OSError:
        return None


def corrected_days(corr):
    """Data days whose published track-record rows may change: only a row with status "corrected" counts, and only if its
    data_date IS the day. A day mentioned in a reason, a logging date or a date range, or any other status, opens nothing."""
    return {r.get("data_date") for r in corr["corrections"] if r.get("status") == "corrected"}


def history_problems(files, root=ROOT):
    """Append-only: what this repository already holds about the past may only grow. A published fingerprint may not
    change or disappear, a confirmed Bitcoin block may not change, and a published track-record row may not change or
    disappear – unless the site's own corrections log has a "corrected" row for exactly that data day. So the past
    cannot be rewritten quietly."""
    out = []
    try:
        raw = files.get("records/corrections.json")
        days = corrected_days(json.loads(raw)) if raw is not None else set()     # no log, no exemption
        old, new = _old(root, "records/verify-index.json"), files.get("records/verify-index.json")
        if old is not None and new is not None:
            was = {p["file"]: p for p in json.loads(old)["proofs"]}
            now = {p["file"]: p for p in json.loads(new)["proofs"]}
            for k, p in sorted(was.items()):
                name = k.rsplit("/", 1)[-1]
                q = now.get(k)
                if q is None:
                    out.append(f"records/verify-index.json: the fingerprint {name} was published and is gone")
                elif q.get("fingerprint_sha256") != p.get("fingerprint_sha256"):
                    out.append(f"records/verify-index.json: the SHA-256 of {name} changed")
                elif p.get("bitcoin_status") == "confirmed" and (q.get("bitcoin_status") != "confirmed"
                                                                 or q.get("bitcoin_block") != p.get("bitcoin_block")):
                    out.append(f"records/verify-index.json: the confirmed Bitcoin block of {name} changed")
                elif (q.get("date"), q.get("kind"), q.get("version"), q.get("counts_in_track_record")) != \
                        (p.get("date"), p.get("kind"), p.get("version"), p.get("counts_in_track_record")):
                    out.append(f"records/verify-index.json: the day / kind / version of {name} changed")
        for path, cols in (("records/performance-outcomes.csv", ("end_date", "tier", "rel_return_pct")),
                           ("records/performance-dropped.csv", ("end_date", "tier"))):
            old, new = _old(root, path), files.get(path)
            if old is None or new is None:
                continue

            def rows(b):
                return {(r["horizon_d"], r["signal_date"], r["token"]): r
                        for r in csv.DictReader(io.StringIO(b.decode("utf-8")))}
            was, now = rows(old), rows(new)
            for k, r in sorted(was.items()):
                if r["signal_date"] in days or r.get("end_date") in days:
                    continue                    # this data day was publicly corrected: an explained change
                q = now.get(k)
                if q is None:
                    out.append(f"{path}: the row {k[0]}d {k[1]} {k[2]} was published and is gone")
                elif any(q.get(c) != r.get(c) for c in cols):
                    out.append(f"{path}: the row {k[0]}d {k[1]} {k[2]} changed")
    except Exception as e:   # noqa: BLE001 – a record that cannot be compared is a problem, not a pass
        out.append(f"history check could not run: {type(e).__name__}: {str(e)[:120]}")
    return out[:20]


def extra_files(root=ROOT):
    """Files in the working tree that are on no list (R3) – hidden files included; any symlink is reported."""
    allowed = set(ALLOW) | GENERATED | STATIC
    out = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x != ".git"]
        for x in list(dirs):
            if os.path.islink(os.path.join(d, x)):
                out.append(os.path.relpath(os.path.join(d, x), root).replace(os.sep, "/") + " (symlink)")
        for n in names:
            p = os.path.join(d, n)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                out.append(rel + " (symlink)")
            elif rel not in allowed and not rel.endswith(".pyc") and "/__pycache__/" not in "/" + rel:
                out.append(rel)
    return sorted(out)


def write(files, root=ROOT):
    for repo_path in files:
        if repo_path not in set(ALLOW) | GENERATED or ".." in repo_path.split("/"):
            raise RuntimeError(f"refusing to write {repo_path}")
    for repo_path, data in files.items():
        p = os.path.join(root, repo_path)
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--write", action="store_true")
    g.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        # a record the site does not publish yet has no file here: it is not listed until it has been synced once
        print("\n".join(sorted(p for p in set(ALLOW) | GENERATED
                               if p not in NOT_YET_LIVE or os.path.exists(os.path.join(ROOT, p)))))
        return 0
    files, problems = collect()
    problems += [f"{x}: not on the allow-list" for x in extra_files()]
    if files:
        problems += history_problems(files)
    for p in problems:
        print("::error::" + p)
    if problems:
        print(f"STOP: {len(problems)} problem(s) – nothing written.")
        return 1
    if a.write:
        write(files)
    print(f"OK: {len(files)} files checked" + (", written." if a.write else " (check only)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
