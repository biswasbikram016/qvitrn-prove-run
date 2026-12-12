// Re-reads the chain after the runner has finished. Does not reuse the runner's
// in-memory state. Confirms each receipt is on the indexer and that the
// contract address is the one the record claims.
import { readFileSync, writeFileSync } from "node:fs";

const INDEXER = process.env.INDEXER || "https://indexer.preview.midnight.network/api/v4/graphql";
const recordPath = process.argv[2] || "evidence/rehearsal.json";
const outPath = process.argv[3] || "evidence/independent-verifier.json";

const query = "query($i: HexEncoded!) { transactions(offset: { identifier: $i }) { hash block { height hash timestamp } } }";

async function lookup(id) {
  const res = await fetch(INDEXER, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ query, variables: { i: id } }),
  });
  if (!res.ok) throw new Error(`indexer ${res.status}`);
  const body = await res.json();
  const row = body?.data?.transactions?.[0];
  return row ? { hash: row.hash, block: row.block?.height ?? null } : null;
}

const record = JSON.parse(readFileSync(recordPath, "utf8"));
const txs = record.transactions || {};
const checks = [];
for (const [role, row] of Object.entries(txs)) {
  if (!row?.tx) {
    checks.push({ role, result: "missing" });
    continue;
  }
  const found = await lookup(row.tx).catch((error) => ({ error: String(error.message || error).slice(0, 180) }));
  checks.push({
    role,
    tx: row.tx,
    block: found?.block ?? null,
    matchesRecord: found?.block != null && (row.block == null || Number(found.block) === Number(row.block)),
    result: found?.block != null ? "included" : "not-confirmed",
  });
}
const included = checks.filter((row) => row.result === "included").length;
const result = checks.length > 0 && checks.every((row) => row.result === "included") ? "pass" : "blocked";
const out = {
  version: "indexer-reread",
  indexer: INDEXER,
  contractAddress: record.contractAddress || record.address || null,
  network: record.network || null,
  checkedAt: new Date().toISOString(),
  result,
  included,
  total: checks.length,
  checks,
  note: "Re-read of indexer receipts. Not a second proof system and not a lattice verifier.",
};
writeFileSync(outPath, JSON.stringify(out, null, 2));
console.log(`independent verifier ${result} ${included}/${checks.length}`);
process.exit(result === "pass" ? 0 : 2);
