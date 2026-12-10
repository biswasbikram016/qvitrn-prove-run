from pathlib import Path

p = Path("scripts/hybrid7/run-rehearsal.mjs")
text = p.read_text()

needle = 'import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
repl = 'import { execFileSync } from "node:child_process";\nimport { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";'
if needle not in text:
    raise SystemExit("import needle missing")
text = text.replace(needle, repl, 1)

old_call = """async function call(providers, compiled, address, circuitId, args) {
  await assertLocalProofServer(providers.proofServerUrl);
  return idOf(await submitCallTx(providers, {
    compiledContract: compiled,
    contractAddress: address,
    privateStateId: \"hybrid7\",
    circuitId,
    args,
  }));
}"""
new_call = """function proofServerUp() {
  try {
    execFileSync(\"curl\", [\"-sf\", \"--max-time\", \"2\", \"http://127.0.0.1:6300/version\"], { stdio: \"ignore\" });
    return true;
  } catch {
    return false;
  }
}
function restartProofServer() {
  log(\"restarting proof server\");
  try { execFileSync(\"docker\", [\"restart\", \"proof-server\"], { stdio: \"ignore\" }); }
  catch { log(\"proof server restart failed\"); }
  const deadline = Date.now() + 120_000;
  let stable = 0;
  while (Date.now() < deadline) {
    if (proofServerUp()) stable += 1;
    else stable = 0;
    if (stable >= 3) {
      try { log(execFileSync(\"free\", [\"-m\"], { encoding: \"utf8\" }).trim().split(\"\\n\").slice(0, 2).join(\" | \")); } catch {}
      return;
    }
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 1500);
  }
  throw new Error(\"proof server did not return\");
}
async function call(providers, compiled, address, circuitId, args) {
  let last = \"proof server did not stay up\";
  for (let attempt = 1; attempt <= 4; attempt += 1) {
    try {
      restartProofServer();
      await assertLocalProofServer(providers.proofServerUrl);
      return idOf(await submitCallTx(providers, {
        compiledContract: compiled,
        contractAddress: address,
        privateStateId: \"hybrid7\",
        circuitId,
        args,
      }));
    } catch (error) {
      last = String(error?.message || error);
      log(`proof attempt ${attempt}: ${last.slice(0, 200)}`);
      if (!/proof server|fetch failed|ECONNREFUSED|ECONNRESET|socket|did not return/i.test(last)) throw error;
    }
  }
  throw new Error(last);
}"""
if old_call not in text:
    raise SystemExit("call needle missing")
text = text.replace(old_call, new_call, 1)

old_app = """async function appOf(providers, mod, address, accounts) {
  const state = await providers.publicDataProvider.queryContractState(address);
  if (!state) return null;
  const view = mod.ledger(state.data);"""
new_app = """async function appOf(providers, mod, address, accounts) {
  const read = await providers.publicDataProvider.queryContractState(address);
  if (!read?.contractState?.deserialize) {
    log(`state not ready: ${read ? Object.keys(read).join(\",\") : \"none\"} era=${read?.contractState?.era ?? \"none\"}`);
    return null;
  }
  let view;
  try {
    const runtime = await import(\"@midnight-ntwrk/compact-runtime\");
    const decoded = read.contractState.deserialize({ v9: runtime.ContractState });
    view = mod.ledger(decoded.data);
    log(`state decoded era=${read.contractState.era ?? \"?\"}`);
  } catch (error) {
    log(`state decode failed: ${String(error?.message || error).slice(0, 240)}`);
    return null;
  }"""
if old_app not in text:
    raise SystemExit("appOf needle missing")
text = text.replace(old_app, new_app, 1)
old_cursor = "const cursor = view?.accounts?.[0]?.cursor;"
new_cursor = """const cursor = view?.accounts?.[0]?.cursor;
      log(`cursor ${cursor ? cursor.slice(0, 12) : \"none\"} registered=${view?.accounts?.[0]?.registered ?? false} bal=${view?.accounts?.[0]?.balance ?? \"?\"}`);"""
if old_cursor not in text:
    raise SystemExit("cursor needle missing")
text = text.replace(old_cursor, new_cursor, 1)
needle_deadline = """const deadline = Date.now() + 180_000;
    while (Date.now() < deadline) {
      const view = await appOf"""
if needle_deadline not in text:
    raise SystemExit("cursor deadline missing")
text = text.replace(needle_deadline, needle_deadline.replace("180_000", "300_000"), 1)
p.write_text(text)
print("patched")
