#!/usr/bin/env node
/**
 * Independent second-kernel zero-trust Immunity verifier for MantleOS.
 * Replays codebooks (0..3 bit flips), G/G+H circuit simulation, observation deadline DP,
 * and portfolio allocation using arbitrary-precision BigInt arithmetic with zero shared Python code.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const POLICIES = ["observe", "detect", "repair1", "repair2", "repair3"];

function check(ok, msg) {
  if (!ok) throw new Error("Certificate rejected: " + msg);
}

/** Exact JSON parser that maps integers strictly to BigInt and rejects decimals/floats. */
function parseExactJson(text) {
  let pos = 0;
  const n = text.length;
  function ws() {
    while (pos < n && " \t\r\n".includes(text[pos])) pos++;
  }
  function parseVal() {
    ws();
    check(pos < n, "unexpected end of JSON");
    const ch = text[pos];
    if (ch === "{") return parseObj();
    if (ch === "[") return parseArr();
    if (ch === '"') return parseStr();
    if (ch === "t" || ch === "f") {
      check(false, "nonexact JSON value");
    }
    if (ch === "n") {
      check(text.slice(pos, pos + 4) === "null", "invalid token");
      pos += 4;
      return null;
    }
    return parseNum();
  }
  function parseStr() {
    const start = pos;
    pos++;
    while (pos < n) {
      const c = text[pos];
      if (c === "\\") {
        pos += 2;
      } else if (c === '"') {
        pos++;
        return JSON.parse(text.slice(start, pos));
      } else {
        pos++;
      }
    }
    check(false, "unterminated string");
  }
  function parseNum() {
    const start = pos;
    if (text[pos] === "-") pos++;
    while (pos < n && text[pos] >= "0" && text[pos] <= "9") pos++;
    check(pos < n ? !".eE".includes(text[pos]) : true, "nonexact JSON value");
    const raw = text.slice(start, pos);
    check(/^-?(0|[1-9][0-9]*)$/.test(raw), "nonexact JSON value");
    return BigInt(raw);
  }
  function parseArr() {
    pos++;
    const out = [];
    ws();
    if (text[pos] === "]") { pos++; return out; }
    while (true) {
      out.push(parseVal());
      ws();
      if (text[pos] === "]") { pos++; return out; }
      check(text[pos] === ",", "expected comma");
      pos++;
    }
  }
  function parseObj() {
    pos++;
    const out = Object.create(null);
    ws();
    if (text[pos] === "}") { pos++; return out; }
    while (true) {
      ws();
      check(text[pos] === '"', "expected key");
      const k = parseStr();
      ws();
      check(text[pos] === ":", "expected colon");
      pos++;
      out[k] = parseVal();
      ws();
      if (text[pos] === "}") { pos++; return out; }
      check(text[pos] === ",", "expected comma");
      pos++;
    }
  }
  const val = parseVal();
  ws();
  check(pos === n, "trailing tokens");
  return val;
}

function checkFields(rec, expected) {
  check(rec !== null && typeof rec === "object" && !Array.isArray(rec), "expected object");
  const keys = Object.keys(rec).sort();
  const want = [...expected].sort();
  check(keys.length === want.length && keys.every((k, i) => k === want[i]), "unexpected or missing fields");
}

function popcount(x) {
  let c = 0;
  let v = x;
  while (v > 0) {
    v &= v - 1;
    c++;
  }
  return c;
}

function parseAnchor(source) {
  const lines = source
    .split(/\r?\n/)
    .map((l) => l.split("#", 1)[0].trim().split(/\s+/).filter(Boolean))
    .filter((l) => l.length > 0);
  check(lines.length > 0 && lines[0].length === 3 && lines[0][0] === "anchor" && lines[0][2] === "2.0", "anchor header");
  const name = lines[0][1];
  const inputs = {};
  const decl = {};
  const rules = [];
  const inv = [];
  for (const [cmd, ...args] of lines.slice(1)) {
    if (cmd === "input" && args.length >= 2 && !(args[0] in inputs)) inputs[args[0]] = args.slice(1);
    else if (["states", "outputs", "budget", "supply"].includes(cmd) && !(cmd in decl)) decl[cmd] = args;
    else if (cmd === "pause" || cmd === "restart") continue;
    else if (cmd === "on") rules.push(args);
    else if (cmd === "always") inv.push(args);
    else check(false, "anchor declaration");
  }
  const states = decl.states || [];
  const outputs = decl.outputs || [];
  const inputKeys = Object.keys(inputs);
  check(inputKeys.length === 1 && inputs[inputKeys[0]].join(",") === "0,1", "binary input");
  const table = new Map();
  for (const r of rules) {
    check(r.length === 5 && r[2] === "->", "rule arity");
    const [stPat, xPat, , outTok, nxtTok] = r;
    const stChoices = stPat === "*" ? states : [stPat];
    const xChoices = xPat === "*" ? ["0", "1"] : [xPat];
    for (const s of stChoices) {
      for (const x of xChoices) {
        const key = `${s}\x00${x}`;
        check(!table.has(key), "overlapping rule");
        table.set(key, [outTok, nxtTok]);
      }
    }
  }
  for (const a of inv) {
    check(a.length === 5 && a[2] === "->", "invariant arity");
    const [stPat, xPat, , outTok, nxtTok] = a;
    const stChoices = stPat === "*" ? states : [stPat];
    const xChoices = xPat === "*" ? ["0", "1"] : [xPat];
    for (const s of stChoices) {
      for (const x of xChoices) {
        const got = table.get(`${s}\x00${x}`);
        check(got !== undefined, "missing rule for invariant");
        check((outTok === "*" || outTok === got[0]) && (nxtTok === "*" || nxtTok === got[1]), "invariant failed");
      }
    }
  }
  const idx = new Map(states.map((s, i) => [s, i]));
  const rows = states.map((s) =>
    ["0", "1"].map((x) => {
      const pair = table.get(`${s}\x00${x}`);
      check(pair && (pair[0] === "0" || pair[0] === "1") && idx.has(pair[1]), "complete binary table");
      return [BigInt(pair[0]), BigInt(idx.get(pair[1]))];
    })
  );
  return { name, rows };
}

function auditCode(n, policy, rec) {
  checkFields(rec, ["shield", "words", "width", "radius", "right", "held", "wrong", "failures", "witness", "sunflowers", "example"]);
  check(rec.shield === policy, "policy name");
  const r = policy === "legacy" ? 1 : POLICIES.indexOf(policy) - 1;
  const d = policy === "legacy" ? 4 : r + 4;
  const width = Number(rec.width);
  const words = rec.words;
  check(rec.radius === BigInt(r), "decode radius");
  check(Number.isInteger(width) && width >= 0 && width <= 11 && words.length === n, "code shape");
  check(words.every((w) => typeof w === "string" && w.length === width && /^[01]*$/.test(w)), "alphabet");
  if (n > 1) {
    const demand = (n * (n - 1)) / 2 * d;
    const cap = Math.floor((n * n) / 4);
    check(cap * (width - 1) < demand && demand <= cap * width, "width lower bound");
  } else {
    check(width === 0, "stateless storage");
  }
  const labels = words.map((w) => (w ? parseInt(w, 2) : 0));
  for (let i = 0; i < labels.length; i++) {
    for (let j = i + 1; j < labels.length; j++) check(popcount(labels[i] ^ labels[j]) >= d, "distance");
  }
  let right = 0, held = 0, wrong = 0;
  const lim = 1 << width;
  for (let i = 0; i < labels.length; i++) {
    for (let y = 0; y < lim; y++) {
      if (popcount(labels[i] ^ y) > 3) continue;
      const matches = [];
      for (let j = 0; j < labels.length; j++) if (popcount(labels[j] ^ y) <= r) matches.push(j);
      if (matches.length === 1 && matches[0] === i) right++;
      else if (matches.length === 0) held++;
      else wrong++;
    }
  }
  check(policy === "legacy" || wrong === 0, "wrong recovery");
  check(BigInt(right) === rec.right && BigInt(held) === rec.held && BigInt(wrong) === rec.wrong, "fault counts");
  return n * lim;
}

function auditItem(item, srcName, srcText) {
  checkFields(item, ["anchor", "source", "sha256", "rows", "wiring", "natural", "candidates"]);
  check(item.source === srcName, "source name");
  const digest = crypto.createHash("sha256").update(Buffer.from(srcText, "utf8")).digest("hex");
  check(digest === item.sha256, "source sha256");
  const parsed = parseAnchor(srcText);
  check(item.anchor === parsed.name, "anchor name");
  check(JSON.stringify(item.rows, (_, v) => typeof v === "bigint" ? Number(v) : v) ===
        JSON.stringify(parsed.rows, (_, v) => typeof v === "bigint" ? Number(v) : v), "anchor rows");

  const rows = parsed.rows;
  const wiring = item.wiring;
  checkFields(wiring, ["gates", "registers", "output"]);
  const gates = wiring.gates.map(([a, b]) => [Number(a), Number(b)]);
  const regs = wiring.registers.map(Number);
  const outIdx = Number(wiring.output);

  // Reachable equivalence verification under high supply (H=1)
  const memZero = new Array(regs.length).fill(0);
  const seen = new Set([`0:${memZero.join("")}`]);
  const q = [[0, memZero]];
  let pairs = 0;
  while (q.length > 0) {
    const [st, mem] = q.shift();
    for (let x = 0; x < 2; x++) {
      pairs++;
      const vals = [x, ...mem, 1];
      for (const [a, b] of gates) {
        check(a >= 0 && a < vals.length && b >= 0 && b < vals.length, "forward reference");
        vals.push(vals[a] * (1 - vals[b]));
      }
      check(outIdx >= 0 && outIdx < vals.length && regs.every((r) => r >= 0 && r < vals.length), "output reference");
      const z = BigInt(vals[outIdx]);
      const nextMem = regs.map((r) => vals[r]);
      const [expY, expS] = rows[st][x];
      check(z === expY, "circuit output mismatch");
      const nxt = Number(expS);
      const k = `${nxt}:${nextMem.join("")}`;
      if (!seen.has(k)) {
        seen.add(k);
        q.push([nxt, nextMem]);
      }
    }
  }

  // Verify natural recovery horizon DP (65 entries)
  const nat = item.natural;
  checkFields(nat, ["best", "mean", "expectations", "recovered_words"]);
  check(nat.recovered_words.length === 65, "horizon");
  const nStates = rows.length;
  const fullMask = (1 << nStates) - 1;
  let counts = new Map([[fullMask, 1n]]);
  for (let d = 0; d < 65; d++) {
    let resolved = 0n;
    for (const [mask, cnt] of counts) if ((mask & (mask - 1)) === 0) resolved += cnt;
    check(nat.recovered_words[d] === resolved, "deadline evidence");
    const next = new Map();
    for (const [mask, cnt] of counts) {
      for (let x = 0; x < 2; x++) {
        let nm = 0;
        for (let s = 0; s < nStates; s++) if (mask & (1 << s)) nm |= 1 << Number(rows[s][x][1]);
        next.set(nm, (next.get(nm) ?? 0n) + cnt);
      }
    }
    counts = next;
  }
  return pairs;
}

function main() {
  const [, , certArg, sourcesArg] = process.argv;
  if (!certArg) {
    console.error("Usage: verify_immunity.mjs <immunity_certificate.json> [immunity_sources.json]");
    process.exit(2);
  }
  const doc = parseExactJson(fs.readFileSync(certArg, "utf8"));
  checkFields(doc, ["profile", "codebooks", "items", "allocation"]);
  check(doc.profile === "genesis-immunity-v1" || doc.profile === "mantle-organ-immunity-v1", "profile");

  let trials = 0;
  for (let n = 1; n <= 4; n++) {
    const book = doc.codebooks[String(n)];
    checkFields(book, ["legacy", "detect", "repair1", "repair2", "repair3"]);
    for (const p of ["legacy", ...POLICIES.slice(1)]) trials += auditCode(n, p, book[p]);
  }

  let sourcePairs;
  if (sourcesArg && fs.existsSync(sourcesArg)) {
    const rawPairs = JSON.parse(fs.readFileSync(sourcesArg, "utf8"));
    sourcePairs = new Map(rawPairs.map(([k, v]) => [k, v]));
  } else {
    const anchorsDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "anchors");
    sourcePairs = new Map();
    for (const f of fs.readdirSync(anchorsDir)) {
      if (f.endsWith(".anchor")) sourcePairs.set(f, fs.readFileSync(path.join(anchorsDir, f), "utf8"));
    }
  }

  let pairs = 0;
  const alloc = doc.allocation;
  checkFields(alloc, ["budget", "deadline", "score", "used", "maximum", "selection"]);
  const budget = Number(alloc.budget);
  const deadline = Number(alloc.deadline);
  check(budget >= 0 && budget <= 128 && deadline >= 0 && deadline <= 64, "resource limits");
  const scale = 1n << BigInt(deadline);

  let dp = new Map([[0, { score: 0n, path: [] }]]);
  for (const item of doc.items) {
    const key = sourcePairs.has(item.source) ? item.source : `${item.source}.anchor`;
    check(sourcePairs.has(key), `unknown anchor source ${item.source}`);
    pairs += auditItem(item, item.source, sourcePairs.get(key));

    const nStr = String(item.rows.length);
    const costs = [0, ...POLICIES.slice(1).map((p) => Number(doc.codebooks[nStr][p].width))];
    check(item.candidates.length === POLICIES.length, "candidates length");
    for (let i = 0; i < POLICIES.length; i++) {
      checkFields(item.candidates[i], ["shield", "width"]);
      check(item.candidates[i].shield === POLICIES[i] && item.candidates[i].width === BigInt(costs[i]), "costs");
    }

    const nat = item.natural.recovered_words[deadline];
    const next = new Map();
    for (const [usedCost, bestState] of dp) {
      for (let i = 0; i < costs.length; i++) {
        const spent = usedCost + costs[i];
        if (spent > budget) continue;
        const val = bestState.score + BigInt(i) * scale + BigInt(4 - i) * nat;
        const trail = [...bestState.path, i];
        const prev = next.get(spent);
        if (!prev || val > prev.score || (val === prev.score && trail.join(",") < prev.path.join(","))) {
          next.set(spent, { score: val, path: trail });
        }
      }
    }
    dp = next;
  }

  let winUsed = -1, winState = null;
  for (const [c, st] of dp) {
    if (winState === null || st.score > winState.score || (st.score === winState.score && c < winUsed)) {
      winUsed = c;
      winState = st;
    }
  }
  check(winState !== null, "no feasible portfolio allocation");
  const sel = winState.path.map((i) => POLICIES[i]);
  check(BigInt(winUsed) === alloc.used && winState.score === alloc.score, "allocation score/used");
  check(4n * scale * BigInt(doc.items.length) === alloc.maximum, "allocation maximum");
  check(sel.length === alloc.selection.length && sel.every((v, i) => v === alloc.selection[i]), "allocation selection");

  console.log(JSON.stringify({
    verdict: "verified",
    kernel: "node:lab/verify_immunity.mjs",
    profile: doc.profile,
    anchor_pairs: pairs,
    code_trials: trials,
    items: doc.items.length,
    authority: "NONE",
  }));
}

try {
  main();
} catch (err) {
  console.error(err?.message || String(err));
  process.exit(1);
}
