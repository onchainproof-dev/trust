#!/usr/bin/env python3
"""Self-test of the sync guards, offline, with negative controls: every guard must catch its planted problem,
and must NOT block normal public content. Runs before every sync (the workflow stops on any failure)."""
import hashlib
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sync  # noqa: E402

fails = 0


def check(name, ok, info=""):
    global fails
    print(("OK   " if ok else "FAIL ") + name + (f"  [{info}]" if info and not ok else ""))
    if not ok:
        fails += 1


H = "a" * 64
# planted problems are assembled at run time, so this file itself contains no literal secret-shaped string
J = "".join
PLANTED = {
    "RPC URL with key (host not allowed)": J(["rpc = http", "s://eth-mainnet.g.", "alchemy", ".com/v2/", "AbCdEf0123456789xyz"]),
    "key in a URL parameter": J(["https://onchainproof.dev/x?", "dkey=", "AbCdEf0123456789"]),
    "PEM key": J(["-----BEGIN EC ", "PRIVATE KEY-----", "\nMHQCAQEE\n"]),
    "private key with name": J(["PRIVATE", "_KEY=0x", H]),
    "private-key wording": J(["private", "-key: ", H]),
    "seed hex": J(["se", "ed: ", H]),
    "GitHub token": J(["token gh", "p_", "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"]),
    "fine-grained PAT": J(["github", "_pat_", "11ABCDEFG0123456789_abcdefghijklmnopqrstuvwxyz"]),
    "Anthropic-style key": J(["s", "k-ant-", "api03-AbCdEfGhIjKlMnOpQrStUv"]),
    "Stripe-style key": J(["s", "k_live_", "AbCdEfGhIjKlMnOpQrStUv"]),
    "cloud API key id": J(["organizations/", "0" * 8, "-0000-0000-0000-", "0" * 12, "/apiKeys/x"]),
    "secret env value": J(["STATS", "_KEY = 9f8e7d6c"]),
    "JSON-quoted secret": J(['{"CLOUDFLARE_API', '_TOKEN": "AbCdEf0123456789"}']),
    "internal endpoint": J(["GET /inter", "nal/anything"]),
    "closed import": J(["from track", "_record import verdict"]),
    "personal mailbox": J(["write to someone@", "gmail.com"]),
    "other mailbox": J(["write to someone@", "example.hu"]),
    "link to another host": J(["see http", "s://evil.example/onchainproof"]),
}
# link forms that slipped past a loose host pattern (each must be caught; split so this file stays clean)
E_ = "evil.example"
PLANTED.update({
    "user-info + IP": J(["https://onchainproof.dev", "@203.0.113.5/x"]),
    "underscore host": J(["https://onchainproof.dev", "_.", E_, "/"]),
    "percent-escaped dot": J(["https://onchainproof.dev", "%2e", E_, "/"]),
    "non-ASCII host": J(["https://", "\u00e9vil.example/"]),
    "full-width letters": J(["https://", "\uff45\uff56\uff49\uff4c.example/"]),
    "protocol-relative markdown link": J(["[x](", "//", E_, ")"]),
    "bare www": J(["see ", "www.", E_, " for more"]),
    "backslashes": J(["https:", "\\\\", E_]),
    "single slash": J(["https:", "/", E_]),
    "entity-encoded scheme": J(["&#104;ttps:", "//", E_]),
    "wss scheme": J(["wss:", "//", E_, "/socket"]),
    "ftp scheme": J(["ftp:", "//", E_, "/file"]),
    "upper-case host": J(["HTTPS://", "EVIL.EXAMPLE/"]),
    "allowed name as prefix": J(["https://onchainproof.dev", ".", E_, "/"]),
})
for name, text in PLANTED.items():
    check(f"guard catches (negative control): {name}", bool(sync.scan("x.md", text.encode())), text[:30])
check("guard catches an e-mail hidden by JSON escaping",
      bool(sync.scan("x.json", json.dumps({"a": J(["x@", "gmail.com"])}, ensure_ascii=True).replace("@", "\\u0040").encode())))
check("guard catches invalid JSON in a .json file", bool(sync.scan("x.json", b"{not json")))

CLEAN = [
    "see https://onchainproof.dev/terms and https://onchainproof.dev./x and HTTPS://ONCHAINPROOF.DEV/mcp",
    "Content-Type: text/markdown; ratio 3:/4 is not a link; C:\\\\path; time 12:30",
    "x402: pay per call; data: measured",
    f"tx 0x{H} confirmed in block 977636",
    f"fingerprint SHA-256 `{H}`",
    "on synthetic data (tests/test_backtest.py): a signal that knows nothing",
    "contact: contact@onchainproof.dev",
    "risk-adjusted, desk-checked, task-based",
    "plan: terv/rpc-kieses-terv.md",
    "the track record (/performance) and the backtest verdicts",
    "export PRIVATE_KEY=0x...  # never share this key",
    'account = Account.from_key(os.environ["PRIVATE_KEY"])',
    'const pk = (process.env.PRIVATE_KEY || "").trim();',
    "EXPLORERS = ('https://mempool.space/api', 'https://blockstream.info/api')",
    "free under https://onchainproof.dev/free/ and https://creativecommons.org/licenses/by/4.0/",
    "pay to 0x255C404F9810424dd6C05657C7d5c4374Ac30CA9",
]
for text in CLEAN:
    check(f"guard lets normal public text through: {text[:40]}", sync.scan("x.md", text.encode()) == [],
          sync.scan("x.md", text.encode()))
check("guard: too large file", bool(sync.scan("x.md", b"a" * (sync.MAX_BYTES + 1))))
check("guard: binary / non-UTF-8", bool(sync.scan("x.md", b"\xff\xfe\x00")))
check("shape: an HTML page is not a markdown file", not sync.shape_ok("md", b"<html>fallback</html>"))
check("shape: a JSON error body is not code", not sync.shape_ok("code", b'{"error":"not found"}'))
check("shape: a CSV needs a header row", not sync.shape_ok("csv", b"<html>") and sync.shape_ok("csv", b"a,b\n1,2\n"))

try:
    sync._NoRedirect().redirect_request(urllib.request.Request("https://onchainproof.dev/x"), None, 302, "Found", {},
                                        J(["http", "s://evil.example/x"]))
    check("redirects are refused", False)
except urllib.error.HTTPError as e:
    check("redirects are refused", "redirect refused" in str(e))

ABOUT = "Daily DeFi token signal and capital-flow data, measured first-hand on-chain – not a DefiLlama wrapper."
TRUST = "# Trust\n\nLatest data day confirmed in a Bitcoin block: **2026-11-26** – fingerprint"
CONTENT = {"md": b"# Title\n\ntext\n", "json": b'{"ok": true}', "csv": b"a,b\n1,2\n",
           "skill": b"---\nname: x\nversion: 1\n---\n\n# Title\n"}
ex = {k: f"// {k}\n".encode() if k.endswith((".py", ".mjs")) else b"# Examples\n" for k in sync.EXAMPLE_SHA256}
real_pins = dict(sync.EXAMPLE_SHA256)
sync.EXAMPLE_SHA256.update({k: hashlib.sha256(v).hexdigest() for k, v in ex.items()})
by_site = {v[0]: k for k, v in sync.ALLOW.items()}


TOOLS = [{"name": "get_status", "summary": "today's data day and quality gate", "price_usdc": "0"},
         {"name": "get_signal", "summary": "all tokens today: tiers + reasons", "price_usdc": "0.01"}]
CARD = {"remotes": [{"type": "streamable-http", "url": "https://onchainproof.dev/mcp"}], "tools": TOOLS}


def fake(overrides=None, fail=None, about=ABOUT, card=None):
    overrides = overrides or {}

    def f(path):
        if path == fail:
            raise RuntimeError("HTTP 503")
        if path in overrides:
            return overrides[path]
        if path == "/.well-known/mcp.json":
            return json.dumps({**(CARD if card is None else card), "about": about}).encode()
        if path == "/trust.md":
            return TRUST.encode()
        rp = by_site[path]
        return ex[rp] if rp in ex else CONTENT[sync.ALLOW[rp][1]]
    return f


files, probs = sync.collect(fake())
check("clean site: every allowed file + README, no problem", probs == [] and set(files) == set(sync.ALLOW) | {"README.md"}, probs)
readme = files.get("README.md", b"").decode()
check("README: the first line is exactly the headline", readme.splitlines()[:1] == ["# We are building trust!"], readme[:60])
check("README: carries the canonical description and the data day", ABOUT in readme and "2026-11-26" in readme)
files, probs = sync.collect(fake(fail="/terms"))
check("fetch failure: nothing returned, problem named (all or nothing)", files == {} and "fetch failed" in probs[0], probs)
with tempfile.TemporaryDirectory() as d:
    new = "records/performance-dropped.csv"   # the mechanism is tested with a record of its own: the live list may be empty
    _nyl = set(sync.NOT_YET_LIVE)
    sync.NOT_YET_LIVE.add(new)
    files, probs = sync.collect(fake(fail=sync.ALLOW[new][0]), root=d)
    check("a record the site does not publish yet is skipped while this repository has never had it",
          probs == [] and new not in files and set(files) == (set(sync.ALLOW) - {new}) | {"README.md"}, probs)
    os.makedirs(os.path.join(d, os.path.dirname(new)))
    open(os.path.join(d, new), "w").write("a,b\n")
    files, probs = sync.collect(fake(fail=sync.ALLOW[new][0]), root=d)
    check("once it has been synced, the same record missing on the site stops the sync", files == {} and "fetch failed" in probs[0], probs)
    sync.NOT_YET_LIVE.clear()
    sync.NOT_YET_LIVE.update(_nyl)
with tempfile.TemporaryDirectory() as d:
    files, probs = sync.collect(fake(fail="/performance-dropped.csv"), root=d)
    check("a record that is not on the 'not yet live' list and is missing on the site stops the sync, even in a new repository",
          "records/performance-dropped.csv" in sync.NOT_YET_LIVE or (files == {} and "fetch failed" in probs[0]), probs)
# append-only: the past in this repository may only grow
IDX = {"proofs": [{"date": "2026-11-01", "kind": "daily", "version": 1, "counts_in_track_record": True, "file": "x/verify/2026-11-01.txt",
                   "fingerprint_sha256": "aa", "bitcoin_status": "confirmed", "bitcoin_block": 1},
                  {"date": "2026-11-02", "kind": "daily", "version": 1, "counts_in_track_record": True, "file": "x/verify/2026-11-02.txt",
                   "fingerprint_sha256": "bb", "bitcoin_status": "pending", "bitcoin_block": None}]}
OUTC = "horizon_d,signal_date,end_date,token,tier,rel_return_pct\n7,2026-10-20,2026-10-27,LDO,1,-25.0000\n7,2026-10-21,2026-10-28,UNI,2,5.0000\n"
DROP = "horizon_d,signal_date,end_date,token,tier\n14,2026-10-20,2026-11-03,SPK,1\n"


def hist(idx=None, outc=OUTC, drop=DROP, corr=b'{"corrections": []}'):
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "records"))
        open(os.path.join(d, "records/verify-index.json"), "w").write(json.dumps(IDX))
        open(os.path.join(d, "records/performance-outcomes.csv"), "w").write(OUTC)
        open(os.path.join(d, "records/performance-dropped.csv"), "w").write(DROP)
        return sync.history_problems({"records/verify-index.json": json.dumps(idx or IDX).encode(), "records/corrections.json": corr,
                                      "records/performance-outcomes.csv": outc.encode(), "records/performance-dropped.csv": drop.encode()}, d)


def idx_with(i, **kw):
    j = json.loads(json.dumps(IDX))
    j["proofs"][i].update(kw)
    return j


grown = json.loads(json.dumps(IDX))
grown["proofs"].append({"date": "2026-11-03", "kind": "daily", "version": 1, "file": "x/verify/2026-11-03.txt", "fingerprint_sha256": "cc"})
check("history: unchanged, grown (new day, new rows) and pending -> confirmed all pass",
      hist() == [] and hist(grown, OUTC + "7,2026-10-22,2026-10-29,LDO,1,1.0000\n") == []
      and hist(idx_with(1, bitcoin_status="confirmed", bitcoin_block=7)) == [], hist())
check("history: a past fingerprint replaced -> stop", any("SHA-256 of 2026-11-01.txt changed" in x for x in hist(idx_with(0, fingerprint_sha256="zz"))))
check("history: a past fingerprint removed -> stop", any("is gone" in x for x in hist({"proofs": IDX["proofs"][1:]})))
check("history: a confirmed Bitcoin block changed -> stop", any("confirmed Bitcoin block" in x for x in hist(idx_with(0, bitcoin_block=2))))
check("history: confirmed -> pending -> stop", any("confirmed Bitcoin block" in x for x in hist(idx_with(0, bitcoin_status="pending"))))
check("history: 'counts in the track record' moved to another version -> stop",
      any("day / kind / version" in x for x in hist(idx_with(0, counts_in_track_record=False))))
check("history: a bad track-record row removed -> stop", any("7d 2026-10-20 LDO was published and is gone" in x for x in hist(outc=OUTC.replace("7,2026-10-20,2026-10-27,LDO,1,-25.0000\n", ""))))
check("history: a published return rewritten -> stop", any("7d 2026-10-20 LDO changed" in x for x in hist(outc=OUTC.replace("-25.0000", "25.0000"))))
check("history: a dropped observation removed -> stop", any("performance-dropped.csv" in x and "is gone" in x for x in hist(drop=DROP.splitlines()[0] + "\n")))
# the exemption: only a "corrected" row whose data_date is exactly the day (the row's signal date or end date)
def exempt(**kw):
    row = {"date_logged": "2026-11-05", "data_date": "2026-10-01", "status": "corrected", "reason": "x", **kw}
    return hist(outc=OUTC.replace("-25.0000", "-24.0000"), corr=json.dumps({"corrections": [row]}).encode()) == []


check("history: a change is allowed on a corrected data day (signal date or end date)",
      exempt(data_date="2026-10-20") and exempt(data_date="2026-10-27"))
for _name, _kw in (("only in the reason", {"reason": "also seen on 2026-10-20 and 2026-10-27"}),
                   ("only as the logging date", {"date_logged": "2026-10-20"}),
                   ("at the start of a range", {"data_date": "2026-10-20 to 2026-11-04"}),
                   ("at the end of a range", {"data_date": "2026-10-11 to 2026-10-20"}),
                   ("inside a range", {"data_date": "2026-10-11 to 2026-11-04"}),
                   ("in a known_limitation row", {"data_date": "2026-10-20", "status": "known_limitation"}),
                   ("in a row without a status", {"data_date": "2026-10-20", "status": None})):
    check(f"history: the day is {_name} -> stop", not exempt(**_kw))
check("history: an unreadable corrections log is a problem, not a pass",
      any("could not run" in x for x in hist(corr=b"nonsense")) and any("could not run" in x for x in hist(corr=b"{}")))
check("history: a record that cannot be read is a problem, not a pass", hist(outc="nonsense") != [] and any("could not run" in x for x in hist(idx={"other": 1})))
for name, t in (("angle-bracket protocol-relative link", J(["[x](</", "/evil.example/x>)"])), ("spaced protocol-relative link", J(["[x]( /", "/evil.example/x )"])),
                ("reference definition in angle brackets", J(["[x]: </", "/evil.example/x>"])), ("angle link with a title", J(["[x](</", "/evil.example> \"t\")"])),
                ("image in angle brackets", J(["![x](</", "/evil.example/i.png>)"]))):
    check(f"link guard: {name} -> problem", "evil.example" in sync.link_problems(t), sync.link_problems(t))
check("only records, the tool snapshot and the agent guide can be 'not yet live' (never an example, a rule text or the trust page)",
      all((x.startswith("records/") or x in ("mcp/tools.json", "SKILL.md")) and x in sync.ALLOW for x in sync.NOT_YET_LIVE),
      sync.NOT_YET_LIVE)
_card = {**CARD, "about": ABOUT}
try:
    _r1 = sync.build_readme("# t\n", _card, has_skill=True).decode("utf-8")
    _r0 = sync.build_readme("# t\n", _card, has_skill=False).decode("utf-8")
except Exception as _e:   # noqa: BLE001
    _r1 = _r0 = f"error: {_e}"
check("shape: an Agent Skill needs front matter starting with name, then a heading; an HTML page or plain markdown is refused",
      sync.shape_ok("skill", b"---\nname: x\nversion: 1\n---\n\n# T\n") and not sync.shape_ok("skill", b"# T\n")
      and not sync.shape_ok("skill", b"<html>") and not sync.shape_ok("skill", b"---\nversion: 1\n---\n\n# T\n"))
_live = "# t\n- PayAPI Market listing (checked 2026-12-20, daily): live.\n"
_rp = sync.build_readme(_live, _card).decode("utf-8")
_rn = [sync.build_readme(t, _card).decode("utf-8") for t in ("# t\n- PayAPI Market listing: not checked today.\n",
       "# t\n- PayAPI Market listing (checked 2026-12-20): not visible on the page today.\n")]
check("README: the PayAPI badge only while TRUST.md says the listing is live (and then it passes the link guard)",
      sync.PAYAPI_BADGE in _rp and sync.link_problems(_rp) == [] and all("payapi.market" not in r for r in _rn), sync.link_problems(_rp))
_S = "https:" + "/" + "/"   # the template itself must not hold third-party links (R1)
for _u in (_S + "payapi.market/api/other-listing", sync.PAYAPI_LISTING + ".evil.example/x", _S + "payapi.market/",
           _S + "evil.example/?u=" + sync.PAYAPI_LISTING):
    check(f"link guard: only the exact PayAPI URLs are exempt – {_u[:60]} -> problem", sync.link_problems(f"[x]({_u})") != [],
          sync.link_problems(f"[x]({_u})"))
check("README: the SKILL.md line only when the file is synced (no link to a missing file)",
      "[SKILL.md](SKILL.md)" in _r1 and "SKILL.md" not in _r0, (_r1[:80], _r0[:80]))
files, probs = sync.collect(fake({"/examples/python/verify.py": b"# tampered\n"}))
check("example not matching its PINNED SHA-256 -> problem", any("PINNED" in p for p in probs), probs)
# transition: the still-live previous version of an example is accepted next to the pinned one – and nothing else
_prev = dict(sync.EXAMPLE_SHA256_PREVIOUS)
sync.EXAMPLE_SHA256_PREVIOUS.clear()
sync.EXAMPLE_SHA256_PREVIOUS["examples/python/verify.py"] = hashlib.sha256(b"# previous version\n").hexdigest()
files, probs = sync.collect(fake({"/examples/python/verify.py": b"# previous version\n"}))
check("example with the PREVIOUS pinned hash (still live until the next publication) -> accepted", probs == [], probs)
files, probs = sync.collect(fake({"/examples/python/verify.py": b"# a third version\n"}))
check("example matching neither pin -> problem", any("PINNED" in p for p in probs), probs)
sync.EXAMPLE_SHA256_PREVIOUS.clear()
files, probs = sync.collect(fake({"/examples/python/verify.py": b"# previous version\n"}))
check("without a transition entry the previous version is refused", any("PINNED" in p for p in probs), probs)
sync.EXAMPLE_SHA256_PREVIOUS.update(_prev)
check("transition pins: only known examples, 64 hex, never equal to the current pin",
      all(k in real_pins and len(v) == 64 and v != real_pins[k] for k, v in _prev.items()), _prev)
files, probs = sync.collect(fake({"/terms": PLANTED["RPC URL with key (host not allowed)"].encode()}))
check("secret in a fetched page -> problem", any("host" in p for p in probs), probs)
files, probs = sync.collect(fake({"/terms": b"<html>soft 404</html>"}))
check("fallback HTML page in place of a document -> problem", any("unexpected content" in p for p in probs), probs)
check("README: MCP section from the card (address, both tools, free / price, generated note)",
      "## Use it from an MCP client" in readme and "`https://onchainproof.dev/mcp`" in readme
      and "| `get_status` | today's data day and quality gate | free |" in readme
      and "| `get_signal` | all tokens today: tiers + reasons | 0.01 |" in readme and "/.well-known/mcp.json" in readme, readme)
for label, bad in [("no tools", {**CARD, "tools": []}), ("foreign remote", {**CARD, "remotes": [{"url": J(["https", "://x.example/mcp"])}]}),
                   ("pipe in a summary", {**CARD, "tools": [{**TOOLS[0], "summary": "a | b"}]}),
                   ("bad price", {**CARD, "tools": [{**TOOLS[1], "price_usdc": "$0.01"}]}),
                   ("duplicate tool", {**CARD, "tools": [TOOLS[0], TOOLS[0]]}),
                   ("bad tool name", {**CARD, "tools": [{**TOOLS[0], "name": "Get-Status"}]})]:
    files, probs = sync.collect(fake(card=bad))
    check(f"MCP section: {label} -> the sync stops", files == {} and probs, probs)
files, probs = sync.collect(fake(about=""))
check("no canonical description on the site -> stop", files == {} and probs, probs)
files, probs = sync.collect(fake(about=J(["Click http", "s://evil.example/claim"])))
check("README text with a foreign link -> problem", any("README.md" in p and "host" in p for p in probs), probs)
sync.EXAMPLE_SHA256.clear()
sync.EXAMPLE_SHA256.update(real_pins)
del sync.EXAMPLE_SHA256["examples/node/pay.mjs"]
files, probs = sync.collect(fake())
check("an example without a pinned hash -> stop before fetching", files == {} and "pinned" in probs[0], probs)
sync.EXAMPLE_SHA256.update(real_pins)

with tempfile.TemporaryDirectory() as d:
    for rel in ["README.md", "TRUST.md", "tools/sync.py", "secret-notes.txt", "examples/python/extra.py", ".env"]:
        os.makedirs(os.path.join(d, os.path.dirname(rel)), exist_ok=True)
        open(os.path.join(d, rel), "w").write("x")
    os.symlink(os.path.join(d, "TRUST.md"), os.path.join(d, "link.md"))
    got = sync.extra_files(d)
    check("files on no list are named, hidden files and symlinks included (negative control)",
          got == [".env", "examples/python/extra.py", "link.md (symlink)", "secret-notes.txt"], got)
    try:
        sync.write({"../escape.txt": b"x"}, d)
        check("write refuses a path outside the allow-list", False)
    except RuntimeError:
        check("write refuses a path outside the allow-list", not os.path.exists(os.path.join(d, "..", "escape.txt")))

print(f"\nFAILURES: {fails}")
sys.exit(1 if fails else 0)
