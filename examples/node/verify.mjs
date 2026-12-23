// Verify one day without trusting us (Node 18+, no dependencies):
//   node verify.mjs 2026-10-25
// Checks: the fingerprint file's SHA-256 equals the published one, and every original file of the day (/free/DATE/)
// has exactly the SHA-256 listed in the fingerprint. The Bitcoin step (OpenTimestamps proof vs the block's merkle root)
// is in ../python/verify.py (`python verify.py day DATE`).
import { createHash } from "node:crypto";

const SITE = process.env.SITE || "https://onchainproof.dev";
const day = process.argv[2];
const sha = (b) => createHash("sha256").update(Buffer.from(b)).digest("hex");
const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u}: HTTP ${r.status}`); return new Uint8Array(await r.arrayBuffer()); };
let fails = 0;
let compared = 0;   // how many of the day's files were actually compared with the fingerprint
const ok = (c, what) => { console.log((c ? "OK    " : "FAIL  ") + what); if (!c) fails++; };

const idx = JSON.parse(Buffer.from(await get(`${SITE}/verify/index.json`)).toString());
// (nov. 9.) egy nap minden lenyomat-változata (ugyanaznapi újrafuttatás = v2; az eredménysorba a v1 számít)
const entries = idx.proofs.filter((p) => p.date === day && p.kind === "daily");
if (!entries.length) { console.log(`FAIL  ${day} is not in /verify/index.json`); process.exit(1); }
const freeDay = JSON.parse(Buffer.from(await get(`${SITE}/free/index.json`)).toString()).days.find((d) => d.date === day);
for (const [i, entry] of entries.entries()) {
  const ver = entry.version ?? i + 1;
  const tag = entries.length > 1 ? `${day} v${ver}` : day;
  const fp = await get(entry.file);
  ok(sha(fp) === entry.fingerprint_sha256, `${tag}: fingerprint file SHA-256 = published value`);
  const lines = Object.fromEntries(Buffer.from(fp).toString().split("\n")
    .map((l) => l.trim().split(/\s+/)).filter((p) => p.length === 2 && p[0].length === 64).map(([h, p]) => [p, h]));
  let v = freeDay?.verifiable ? (freeDay.versions || []).find((x) => x.fingerprint === entry.file) : null;
  if (!v && freeDay?.verifiable && !freeDay.versions && ver === 1) v = freeDay;
  if (!v || v.verifiable === false || !v.files) console.log(`NOTE  ${tag}: original files are not free (yet)`);
  else for (const [p, h] of Object.entries(lines)) {
    const name = p.split("/").pop();
    ok(Boolean(v.files[name]) && sha(await get(v.files[name])) === h, `${tag}: ${name} is byte-identical`);
    compared++;
  }
  console.log("Bitcoin:", entry.bitcoin_status, entry.bitcoin_block ? `block ${entry.bitcoin_block}` : "", "– full check: python verify.py day", day);
}
// (nov. 9.) ez a Node-változat a Bitcoin-lépést NEM végzi el -> soha nem írja ki, hogy „ALL CHECKS PASSED”
if (fails) { console.log(`\n${fails} CHECK(S) FAILED`); process.exit(1); }
// (dec. 22.) "the files match" is only said when files were compared; otherwise only the fingerprint file was read
console.log(compared
  ? `\nPARTIAL: the files match the fingerprint, but the Bitcoin step was not done here – for the full check run: python verify.py day ${day}`
  : `\nPARTIAL: only the fingerprint file was read; the day's files were not compared here (not free yet, or not verifiable), and the Bitcoin step was not done – for the full check run: python verify.py day ${day}`);
process.exit(2);
